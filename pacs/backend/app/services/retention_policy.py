import httpx
from celery import Celery
from datetime import datetime, timedelta
from app.config import settings
from app.database import async_session
from app.models.study import StudyMetadata
from sqlalchemy import select
import asyncio
import logging

logger = logging.getLogger(__name__)

celery_app_retention = Celery(
    "pacs_retention",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

RETENTION_DAYS = 365

@celery_app_retention.task
def enforce_retention_policy():
    async def cleanup():
        async with async_session() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=RETENTION_DAYS)
            query = select(StudyMetadata).where(StudyMetadata.ingested_at < cutoff_date)
            result = await session.execute(query)
            old_studies = result.scalars().all()
            
            for study in old_studies:
                auth = ("pacs-backend", "strong_password_here")
                try:
                    url = f"{settings.ORTHANC_URL}/studies/{study.orthanc_id}"
                    resp = httpx.delete(url, auth=auth)
                    if resp.status_code == 200 or resp.status_code == 404:
                        logger.info(f"Deleted study {study.orthanc_id} from Orthanc")
                    
                    if not study.description or "[ARCHIVED]" not in study.description:
                        study.description = f"[ARCHIVED] {study.description or ''}"
                        await session.commit()
                except Exception as e:
                    logger.error(f"Failed to delete study {study.orthanc_id}: {e}")
                    
    asyncio.run(cleanup())
