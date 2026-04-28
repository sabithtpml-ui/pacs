from fastapi import APIRouter, Depends, Query, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.study import StudyMetadata
from app.auth.oidc_handler import CurrentUser, get_current_user
from app.middleware.audit import audit_action
from app.services.share_links import create_share_link
from typing import Optional, List
from datetime import date
from pydantic import BaseModel

router = APIRouter(prefix="/studies", tags=["studies"])

class StudyResponse(BaseModel):
    id: int
    orthanc_id: str
    study_uid: Optional[str] = None
    patient_name: Optional[str] = None
    patient_id: Optional[str] = None
    study_date: Optional[date] = None
    modality: Optional[str] = None
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None
    num_series: int
    num_instances: int

    class Config:
        from_attributes = True

class CursorPaginatedStudiesResponse(BaseModel):
    items: List[StudyResponse]
    next_cursor: Optional[int] = None
    page_size: int

@router.get("", response_model=CursorPaginatedStudiesResponse)
async def search_studies(
    patient_name: Optional[str] = None,
    patient_id: Optional[str] = None,
    modality: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    site_id: Optional[int] = None,
    cursor: Optional[int] = Query(None),
    page_size: int = Query(20, ge=1, le=100),
    explain: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(StudyMetadata)
    
    if patient_name:
        query = query.where(StudyMetadata.patient_name.ilike(f"%{patient_name}%"))
    if patient_id:
        query = query.where(StudyMetadata.patient_id == patient_id)
    if modality:
        query = query.where(StudyMetadata.modality == modality)
    if date_from:
        query = query.where(StudyMetadata.study_date >= date_from)
    if date_to:
        query = query.where(StudyMetadata.study_date <= date_to)
    if site_id:
        query = query.where(StudyMetadata.site_id == site_id)
        
    if cursor:
        query = query.where(StudyMetadata.id < cursor)
        
    query = query.order_by(StudyMetadata.id.desc()).limit(page_size)
    
    if explain:
        # Week 9 Optimization: Explain Analyze Instrumentation
        from sqlalchemy import text
        raw_sql = str(query.compile(compile_kwargs={"literal_binds": True}))
        explain_query = text(f"EXPLAIN ANALYZE {raw_sql}")
        result = await db.execute(explain_query)
        plan = "\n".join([row[0] for row in result.all()])
        # we still need to return a valid response or raise an exception/return different structure
        # for now we'll return a special response or just print to log and return items
        # better: return it as a list of strings in items? No, type mismatch.
        # Let's return it as a detail if explain is requested.
        raise HTTPException(status_code=200, detail={"plan": plan})

    result = await db.execute(query)
    items = result.scalars().all()
    
    next_cursor = items[-1].id if len(items) == page_size else None
    
    return {
        "items": items,
        "next_cursor": next_cursor,
        "page_size": page_size
    }

@router.get("/by-id/{id}", response_model=StudyResponse)
async def get_study_by_db_id(
    id: int,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(StudyMetadata).where(StudyMetadata.id == id)
    result = await db.execute(query)
    study = result.scalar_one_or_none()
    if not study:
        raise HTTPException(status_code=404, detail="Study not found")
    return study

@router.get("/{orthanc_id}", response_model=StudyResponse)
@audit_action("STUDY_VIEWED", resource_type="study")
async def get_study_detail(
    orthanc_id: str,
    request: Request, # Added Request for middleware state access
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(StudyMetadata).where(StudyMetadata.orthanc_id == orthanc_id)
    result = await db.execute(query)
    study = result.scalar_one_or_none()
    if not study:
        raise HTTPException(status_code=404, detail="Study not found")
    return study

class ShareRequest(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None

@router.post("/{id}/share")
@audit_action("STUDY_SHARED", resource_type="study")
async def share_study(
    id: int,
    request: Request,
    share_req: ShareRequest,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    # RBAC: Only pacs_admin and lead_radio are allowed to share
    user_groups = [g.lower() for g in user.groups]
    is_authorized = "pacs_admin" in user_groups or "lead_radio" in user_groups
    if not is_authorized:
        raise HTTPException(status_code=403, detail="Your role does not have permission to share studies.")

    token = await create_share_link(db, id, user.sub, 24, share_req.username, share_req.password)
    share_url = f"https://localhost/share/{token}"
    return {"share_url": share_url, "token": token}

@router.get("/{id}/thumbnail")
@audit_action("STUDY_THUMBNAIL_ACCESSED", resource_type="study")
async def get_thumbnail(
    id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(StudyMetadata).where(StudyMetadata.id == id)
    result = await db.execute(query)
    study = result.scalar_one_or_none()
    
    if not study or not study.thumbnail_url:
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    
    # Stream the image bytes directly from MinIO through the backend
    # because MinIO's API port is not exposed to the browser
    try:
        from minio import Minio
        from app.config import settings
        import io
        
        client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_USER,
            secret_key=settings.MINIO_PASSWORD,
            secure=False
        )
        
        response = client.get_object("thumbnails", study.thumbnail_url)
        image_bytes = response.read()
        response.close()
        response.release_conn()
        
        return StreamingResponse(
            io.BytesIO(image_bytes),
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=3600"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
