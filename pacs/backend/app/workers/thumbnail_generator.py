import io
import httpx
from celery import Celery
import pydicom
from PIL import Image
from minio import Minio
from app.config import settings
from app.database import async_session
from app.models.study import StudyMetadata
from sqlalchemy import select
import asyncio
import logging
import numpy as np

logger = logging.getLogger(__name__)

celery_app = Celery(
    "pacs_workers",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

# Avoid connecting on import to prevent crashes if MinIO isn't up
def get_minio_client():
    return Minio(
        settings.MINIO_ENDPOINT.replace("http://", "").replace("https://", ""),
        access_key=settings.MINIO_USER,
        secret_key=settings.MINIO_PASSWORD,
        secure=False
    )

def ensure_bucket(client):
    try:
        if not client.bucket_exists("thumbnails"):
            client.make_bucket("thumbnails")
    except Exception as e:
        logger.error(f"Error ensuring bucket: {e}")

@celery_app.task(name="app.workers.thumbnail_generator.generate_study_thumbnail")
def generate_study_thumbnail(study_id: int, orthanc_study_id: str):
    client = get_minio_client()
    ensure_bucket(client)
    
    auth = (settings.ORTHANC_USERNAME, settings.ORTHANC_PASSWORD)
    timeout = httpx.Timeout(30.0)

    try:
        # 1. Fetch instances from the study
        instances_url = f"{settings.ORTHANC_URL}/studies/{orthanc_study_id}/instances"
        with httpx.Client(auth=auth, timeout=timeout) as hclient:
            instances_resp = hclient.get(instances_url)
            instances_resp.raise_for_status()
            instances = instances_resp.json()
            
            if not instances:
                logger.error(f"No instances found for study {orthanc_study_id}")
                return "No instances"
            
            # Use the middle instance or first instance
            # Many series have localizer at the beginning, so middle might be better for some,
            # but usually first is fine for simple PACS.
            instance_id = instances[len(instances)//2]["ID"] if len(instances) > 1 else instances[0]["ID"]
            
            # 2. Get the DICOM file
            dicom_url = f"{settings.ORTHANC_URL}/instances/{instance_id}/file"
            dicom_resp = hclient.get(dicom_url)
            dicom_resp.raise_for_status()
            
        # 3. Process with pydicom
        dicom_bytes = dicom_resp.content
        ds = pydicom.dcmread(io.BytesIO(dicom_bytes))
        
        if not hasattr(ds, 'pixel_array'):
            logger.warning(f"Instance {instance_id} has no pixel array")
            return "No pixel array"
            
        # Extract and normalize pixel data
        image_2d = ds.pixel_array.astype(float)
        
        # Simple windowing for visualization
        if 'WindowCenter' in ds and 'WindowWidth' in ds:
            center = ds.WindowCenter
            width = ds.WindowWidth
            if isinstance(center, (list, pydicom.multival.MultiValue)): center = center[0]
            if isinstance(width, (list, pydicom.multival.MultiValue)): width = width[0]
            
            p_min = center - width // 2
            p_max = center + width // 2
            image_2d = np.clip((image_2d - p_min) / width * 255.0, 0, 255)
        else:
            img_min, img_max = image_2d.min(), image_2d.max()
            if img_max > img_min:
                image_2d = (image_2d - img_min) / (img_max - img_min) * 255.0
            else:
                image_2d.fill(0)
        
        image_uint8 = image_2d.astype('uint8')
        
        # 4. Resize with Pillow
        img = Image.fromarray(image_uint8)
        img = img.convert("RGB")
        img.thumbnail((256, 256), Image.Resampling.LANCZOS)
        
        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format='JPEG', quality=85)
        img_byte_arr.seek(0)
        
        # 5. Upload to MinIO
        object_name = f"{orthanc_study_id}.jpg"
        
        # Ensure endpoint is just host:port for Minio client
        minio_host = settings.MINIO_ENDPOINT.replace("http://", "").replace("https://", "")
        
        client = Minio(
            minio_host,
            access_key=settings.MINIO_USER,
            secret_key=settings.MINIO_PASSWORD,
            secure=False
        )
        
        client.put_object(
            "thumbnails",
            object_name,
            img_byte_arr,
            length=img_byte_arr.getbuffer().nbytes,
            content_type="image/jpeg"
        )
        
        # Store just the object name, the API will handle the bucket
        thumbnail_path = object_name
        
        # 6. Update Database using a new event loop for nested async
        async def update_db_record():
            async with async_session() as session:
                query = select(StudyMetadata).where(StudyMetadata.id == study_id)
                result = await session.execute(query)
                study = result.scalar_one_or_none()
                if study:
                    study.thumbnail_url = thumbnail_path
                    await session.commit()
                    logger.info(f"Updated study {study_id} with thumbnail {thumbnail_path}")
                else:
                    logger.error(f"Study record {study_id} not found during update")

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # In Celery workers, the loop might be running if using certain pools, 
                # but typically run_until_complete is what we want for a synchronous task.
                asyncio.run_coroutine_threadsafe(update_db_record(), loop)
            else:
                loop.run_until_complete(update_db_record())
        except Exception:
            # Fallback if no loop or other issues
            asyncio.run(update_db_record())
        
        return thumbnail_path
        
    except httpx.HTTPError as e:
        logger.error(f"HTTP error fetching DICOM for {orthanc_study_id}: {e}")
        return f"HTTP error: {e}"
    except Exception as e:
        logger.exception(f"Unexpected error generating thumbnail for {study_id}: {e}")
        return str(e)
