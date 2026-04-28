from app.models.worklist import WorklistItem, WorklistComment
from app.auth.oidc_handler import CurrentUser, get_current_user
from app.middleware.audit import audit_action
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from app.database import get_db
from app.models.study import StudyMetadata
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime, date

router = APIRouter(prefix="/worklist", tags=["worklist"])

class WorklistItemCreate(BaseModel):
    study_id: int
    priority: str = "ROUTINE"
    site_id: Optional[int] = None
    due_date: Optional[datetime] = None

class CommentCreate(BaseModel):
    comment: str

class StudyBrief(BaseModel):
    patient_name: Optional[str] = None
    patient_id: Optional[str] = None
    modality: Optional[str] = None
    study_date: Optional[date] = None

class WorklistItemResponse(BaseModel):
    id: int
    study_id: int
    status: str
    priority: str
    assigned_to: Optional[str] = None
    due_date: Optional[datetime] = None
    study: Optional[StudyBrief] = None

    class Config:
        from_attributes = True

@router.get("", response_model=List[WorklistItemResponse])
async def list_worklist(
    status: Optional[str] = None,
    assigned_to: Optional[str] = None,
    modality: Optional[str] = None,
    site_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(WorklistItem).options(joinedload(WorklistItem.study))
    
    if status:
        query = query.where(WorklistItem.status == status)
    if site_id:
        query = query.where(WorklistItem.site_id == site_id)
    if assigned_to:
        if assigned_to == "unassigned":
            query = query.where(WorklistItem.assigned_to == None)
        else:
            query = query.where(WorklistItem.assigned_to == assigned_to)
            
    if modality:
        query = query.join(WorklistItem.study).where(StudyMetadata.modality == modality)
        
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    items = result.scalars().all()
    return items

@router.post("")
@audit_action("WORKLIST_ITEM_CREATED", resource_type="worklist")
async def create_worklist_item(
    item: WorklistItemCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    db_item = WorklistItem(
        study_id=item.study_id,
        priority=item.priority,
        site_id=item.site_id,
        due_date=item.due_date
    )
    db.add(db_item)
    await db.commit()
    await db.refresh(db_item)
    return {"id": db_item.id, "status": db_item.status}

@router.patch("/{id}/assign")
@audit_action("WORKLIST_ITEM_ASSIGNED", resource_type="worklist")
async def assign_worklist_item(
    id: int,
    assigned_to: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(WorklistItem).where(WorklistItem.id == id)
    result = await db.execute(query)
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
        
    item.assigned_to = assigned_to
    item.status = "IN_REVIEW"
    await db.commit()
    return {"status": "assigned", "item_id": id}

@router.patch("/{id}/status")
@audit_action("WORKLIST_STATUS_CHANGED", resource_type="worklist")
async def update_status(
    id: int,
    status: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(WorklistItem).where(WorklistItem.id == id)
    result = await db.execute(query)
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
        
    item.status = status
    await db.commit()
    return {"status": "updated", "item_id": id}

@router.post("/{id}/comments")
async def add_comment(
    id: int,
    comment_data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    db_comment = WorklistComment(
        worklist_id=id,
        user_id=user.sub,
        comment=comment_data.comment
    )
    db.add(db_comment)
    await db.commit()
    await db.refresh(db_comment)
    return {"id": db_comment.id, "comment": db_comment.comment}
