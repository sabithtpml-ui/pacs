from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.study import StudyMetadata
from app.services.share_links import validate_share_token
from typing import Optional

router = APIRouter(prefix="/public/share", tags=["public_sharing"])

from pydantic import BaseModel

class ShareLoginRequest(BaseModel):
    username: str
    password: str

@router.post("/{token}")
async def get_shared_study(
    token: str,
    login_req: ShareLoginRequest,
    db: AsyncSession = Depends(get_db)
):
    study_id = await validate_share_token(db, token, login_req.username, login_req.password)
    if not study_id:
        raise HTTPException(status_code=403, detail="Invalid credentials, expired, or revoked share link")
    
    query = select(StudyMetadata).where(StudyMetadata.id == study_id)
    result = await db.execute(query)
    study = result.scalar_one_or_none()
    
    if not study:
        raise HTTPException(status_code=404, detail="Study no longer exists")
        
    return {
        "patient_name": study.patient_name,
        "study_date": study.study_date,
        "modality": study.modality,
        "description": study.description,
        "study_uid": study.study_uid
    }
