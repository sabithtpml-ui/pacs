from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models.study import StudyMetadata
from app.models.worklist import WorklistItem
from app.auth.oidc_handler import CurrentUser, get_current_user
from pydantic import BaseModel

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

class DashboardStats(BaseModel):
    total_inventory: int
    awaiting_review: int
    completed_diagnostic: int

@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    # Total inventory
    inventory_query = select(func.count(StudyMetadata.id))
    inventory_result = await db.execute(inventory_query)
    total_inventory = inventory_result.scalar() or 0
    
    # Awaiting Review
    awaiting_query = select(func.count(WorklistItem.id)).where(WorklistItem.status == "NEW")
    awaiting_result = await db.execute(awaiting_query)
    awaiting_review = awaiting_result.scalar() or 0
    
    # Completed Diagnostic (REPORTED in our lifecycle)
    completed_query = select(func.count(WorklistItem.id)).where(WorklistItem.status == "REPORTED")
    completed_result = await db.execute(completed_query)
    completed_diagnostic = completed_result.scalar() or 0
    
    return DashboardStats(
        total_inventory=total_inventory,
        awaiting_review=awaiting_review,
        completed_diagnostic=completed_diagnostic
    )

class ModalityStat(BaseModel):
    name: str
    count: int

@router.get("/modalities", response_model=list[ModalityStat])
async def get_modality_distribution(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(StudyMetadata.modality, func.count(StudyMetadata.id)).group_by(StudyMetadata.modality)
    result = await db.execute(query)
    
    distribution = []
    for row in result.all():
        modality = row[0] or "Unknown"
        count = row[1]
        distribution.append({"name": modality, "count": count})
        
    return distribution
