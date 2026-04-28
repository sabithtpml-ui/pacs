import asyncio
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import async_session
from app.models.study import StudyMetadata, SeriesMetadata
from app.models.worklist import WorklistItem
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

async def fetch_orthanc_changes(last_seq: int):
    async with httpx.AsyncClient(auth=(settings.ORTHANC_USERNAME, settings.ORTHANC_PASSWORD)) as client:
        url = f"{settings.ORTHANC_URL}/changes?since={last_seq}&limit=100"
        response = await client.get(url)
        response.raise_for_status()
        return response.json()

async def fetch_study_details(study_id: str):
    async with httpx.AsyncClient(auth=(settings.ORTHANC_USERNAME, settings.ORTHANC_PASSWORD)) as client:
        url = f"{settings.ORTHANC_URL}/studies/{study_id}"
        response = await client.get(url)
        response.raise_for_status()
        return response.json()

async def fetch_series_details(series_id: str):
    async with httpx.AsyncClient(auth=(settings.ORTHANC_USERNAME, settings.ORTHANC_PASSWORD)) as client:
        url = f"{settings.ORTHANC_URL}/series/{series_id}"
        response = await client.get(url)
        response.raise_for_status()
        return response.json()

async def process_new_study(session: AsyncSession, study_id: str):
    try:
        details = await fetch_study_details(study_id)
        patient_main_dicom = details.get("PatientMainDicomTags", {})
        study_main_dicom = details.get("MainDicomTags", {})
        
        # Check if study already exists
        from sqlalchemy import select
        existing = await session.execute(select(StudyMetadata).where(StudyMetadata.orthanc_id == study_id))
        study_obj = existing.scalar_one_or_none()
        
        study_date_str = study_main_dicom.get("StudyDate", "")
        study_date = None
        if study_date_str and len(study_date_str) == 8:
            try:
                study_date = datetime.strptime(study_date_str, "%Y%m%d").date()
            except:
                pass

        if not study_obj:
            study_obj = StudyMetadata(
                orthanc_id=study_id,
                study_uid=study_main_dicom.get("StudyInstanceUID"),
                patient_name=patient_main_dicom.get("PatientName"),
                patient_id=patient_main_dicom.get("PatientID"),
                study_date=study_date,
                description=study_main_dicom.get("StudyDescription"),
                modality=details.get("ModalitiesInStudy", ["OT"])[0] if details.get("ModalitiesInStudy") else "OT",
                num_series=len(details.get("Series", [])),
            )
            session.add(study_obj)
            await session.flush()
            
            # Create a Worklist Item automatically for new studies
            worklist_item = WorklistItem(
                study_id=study_obj.id,
                status="NEW",
                priority="ROUTINE",
                site_id=study_obj.site_id
            )
            session.add(worklist_item)
        else:
            study_obj.num_series = len(details.get("Series", []))
            
        await session.commit()
        await session.refresh(study_obj)
        
        # Process series
        for series_id in details.get("Series", []):
            await process_new_series(session, study_obj.id, series_id)
            
    except Exception as e:
        logger.error(f"Failed to process study {study_id}: {e}")

async def process_new_series(session: AsyncSession, db_study_id: int, series_id: str):
    try:
        details = await fetch_series_details(series_id)
        main_dicom = details.get("MainDicomTags", {})
        
        from sqlalchemy import select
        existing = await session.execute(select(SeriesMetadata).where(SeriesMetadata.orthanc_id == series_id))
        series_obj = existing.scalar_one_or_none()
        
        if not series_obj:
            series_obj = SeriesMetadata(
                study_id=db_study_id,
                orthanc_id=series_id,
                series_uid=main_dicom.get("SeriesInstanceUID"),
                series_description=main_dicom.get("SeriesDescription"),
                num_instances=len(details.get("Instances", [])),
            )
            session.add(series_obj)
        else:
            series_obj.num_instances = len(details.get("Instances", []))
            
        await session.commit()
    except Exception as e:
        logger.error(f"Failed to process series {series_id}: {e}")

async def sync_loop():
    last_seq = 0
    while True:
        try:
            changes_data = await fetch_orthanc_changes(last_seq)
            changes = changes_data.get("Changes", [])
            last_seq = changes_data.get("Last", last_seq)
            
            async with async_session() as session:
                for change in changes:
                    change_type = change.get("ChangeType")
                    if change_type == "NewStudy":
                        study_id = change.get("ID")
                        await process_new_study(session, study_id)
                        # Trigger thumbnail generation task
                        try:
                            from app.workers.thumbnail_generator import generate_study_thumbnail
                            # We need the DB ID, which is returned by process_new_study or fetched
                            # Actually process_new_study doesn't return it currently.
                            # Let's fetch it or modify process_new_study.
                            # For simplicity, let's fetch it.
                            from sqlalchemy import select
                            result = await session.execute(select(StudyMetadata.id).where(StudyMetadata.orthanc_id == study_id))
                            db_id = result.scalar()
                            if db_id:
                                generate_study_thumbnail.delay(db_id, study_id)
                        except Exception as e:
                            logger.error(f"Failed to trigger thumbnail task: {e}")
                    # Note: Updates or instances could also be handled here
        except Exception as e:
            logger.error(f"Error in sync loop: {e}")
        
        await asyncio.sleep(60)
