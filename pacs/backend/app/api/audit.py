from fastapi import APIRouter, Depends, Query, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.audit_log import AuditLog
from app.auth.oidc_handler import CurrentUser, get_current_user
from app.auth.rbac import require_roles, Role
from typing import Optional
from datetime import date
import csv
from io import StringIO

router = APIRouter(prefix="/audit", tags=["audit"])

@router.get("")
async def list_audit_logs(
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN))
):
    query = select(AuditLog)
    
    if user_id:
        query = query.where(AuditLog.user_id == user_id)
    if action:
        query = query.where(AuditLog.action == action)
    if date_from:
        query = query.where(AuditLog.timestamp >= date_from)
    if date_to:
        query = query.where(AuditLog.timestamp <= date_to)
        
    query = query.order_by(AuditLog.timestamp.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    logs = result.scalars().all()
    
    return logs

@router.get("/export")
async def export_audit_logs(
    format: str = "csv",
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN))
):
    if format != "csv":
        raise HTTPException(status_code=400, detail="Only CSV export is supported")
        
    query = select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(1000)
    result = await db.execute(query)
    logs = result.scalars().all()
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Timestamp", "User ID", "User Email", "Action", "Resource Type", "Resource ID", "IP Address"])
    
    for log in logs:
        writer.writerow([
            log.timestamp, log.user_id, log.user_email, log.action,
            log.resource_type, log.resource_id, log.ip_address
        ])
        
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=audit_export.csv"}
    )
