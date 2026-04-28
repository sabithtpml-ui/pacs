from app.models.report import Report
from app.models.study import StudyMetadata
from app.auth.oidc_handler import CurrentUser, get_current_user
from app.middleware.audit import audit_action
from app.services.pdf_generator import generate_report_pdf, upload_report_pdf
from app.services.integrations import dispatch_webhook
from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.config import settings
from minio import Minio
from datetime import datetime
from datetime import timedelta
from typing import Optional
from pydantic import BaseModel

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/study/{study_id}")
async def get_report_by_study(
    study_id: int,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(Report).where(Report.study_id == study_id)
    result = await db.execute(query)
    report = result.scalar_one_or_none()
    return report

class ReportCreate(BaseModel):
    study_id: int
    worklist_id: Optional[int] = None
    content: str = ""

class ReportUpdate(BaseModel):
    content: str

@router.get("", response_model=list)
async def list_reports(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(Report).order_by(Report.updated_at.desc())
    result = await db.execute(query)
    reports = result.scalars().all()
    # Eagerly load study metadata for each report
    from app.models.study import StudyMetadata
    report_list = []
    for r in reports:
        study_query = select(StudyMetadata).where(StudyMetadata.id == r.study_id)
        study_res = await db.execute(study_query)
        study = study_res.scalar_one_or_none()
        report_list.append({
            "id": r.id,
            "study_id": r.study_id,
            "patient_name": study.patient_name if study else "Unknown",
            "patient_id": study.patient_id if study else "Unknown",
            "status": r.status,
            "created_at": r.created_at,
            "updated_at": r.updated_at
        })
    return report_list

@router.post("")
@audit_action("REPORT_CREATED", resource_type="report")
async def create_report(
    report_in: ReportCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    # RBAC Check: Only Admin, Clinician, Radiologist can create reports
    user_groups = [g.lower() for g in user.groups]
    is_authorized = any(g in ["pacs_admin", "clinical_leaf", "lead_radio"] for g in user_groups)
    if not is_authorized:
        raise HTTPException(status_code=403, detail="Your role does not have permission to create reports.")
    
    db_report = Report(
        study_id=report_in.study_id,
        worklist_id=report_in.worklist_id,
        author_id=user.sub,
        content=report_in.content
    )
    db.add(db_report)
    
    # Update worklist status if linked
    if report_in.worklist_id:
        from app.models.worklist import WorklistItem
        worklist_query = select(WorklistItem).where(WorklistItem.id == report_in.worklist_id)
        worklist_result = await db.execute(worklist_query)
        worklist_item = worklist_result.scalar_one_or_none()
        if worklist_item:
            worklist_item.status = "IN_REVIEW"
    
    await db.commit()
    await db.refresh(db_report)
    return {"id": db_report.id, "status": db_report.status}

@router.put("/{id}")
async def update_report(
    id: int,
    report_in: ReportUpdate,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    # RBAC Check: Only Admin, Clinician, Radiologist can update reports
    user_groups = [g.lower() for g in user.groups]
    is_authorized = any(g in ["pacs_admin", "clinical_leaf", "lead_radio"] for g in user_groups)
    if not is_authorized:
        raise HTTPException(status_code=403, detail="Your role does not have permission to modify reports.")

    query = select(Report).where(Report.id == id)
    result = await db.execute(query)
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    report.content = report_in.content
    await db.commit()
    return {"status": "updated", "id": id}

@router.patch("/{id}/finalize")
@audit_action("REPORT_FINALIZED", resource_type="report")
async def finalize_report(
    id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    # RBAC Check: Only Admin, Clinician, Radiologist can finalize reports
    user_groups = [g.lower() for g in user.groups]
    is_authorized = any(g in ["pacs_admin", "clinical_leaf", "lead_radio"] for g in user_groups)
    if not is_authorized:
        raise HTTPException(status_code=403, detail="Your role does not have permission to finalize reports.")

    query = select(Report).where(Report.id == id)
    result = await db.execute(query)
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    report.status = "FINALIZED"
    await db.commit()
    return {"status": "FINALIZED", "id": id}

class SignRequest(BaseModel):
    sign_type: Optional[str] = "DIGITAL"
    signature_data: Optional[str] = None

@router.patch("/{id}/sign")
@audit_action("REPORT_SIGNED", resource_type="report")
async def sign_report(
    id: int,
    request: Request,
    background_tasks: BackgroundTasks,
    sign_type: Optional[str] = "DIGITAL", # Backward compatibility
    sign_req: Optional[SignRequest] = Body(None), # Explicitly mark as body
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    # RBAC Check: Only Admin, Clinician, Radiologist can sign reports
    user_groups = [g.lower() for g in user.groups]
    is_authorized = any(g in ["pacs_admin", "clinical_leaf", "lead_radio"] for g in user_groups)
    if not is_authorized:
        raise HTTPException(status_code=403, detail="Your role does not have permission to sign reports.")

    query = select(Report).where(Report.id == id)
    result = await db.execute(query)
    report = result.scalar_one_or_none()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    if not report.content:
        raise HTTPException(status_code=400, detail="Report content is empty. Please save findings before signing.")
        
    # Use body if provided, else fallback to query param
    final_sign_type = sign_type
    signature_base64 = None
    
    if sign_req:
        if sign_req.sign_type:
            final_sign_type = sign_req.sign_type
        signature_base64 = sign_req.signature_data
    
    sign_type = final_sign_type # Re-assign for clarity
    
    # Get study info for PDF
    study_query = select(StudyMetadata).where(StudyMetadata.id == report.study_id)
    study_result = await db.execute(study_query)
    study = study_result.scalar_one_or_none()
    
    patient_name = study.patient_name if study else "Unknown"
    patient_id = study.patient_id if study else "Unknown"
    
    # Generate and upload PDF
    pdf_buffer = generate_report_pdf(id, patient_name, patient_id, report.content or "", sign_type, signature_base64)
    object_name = await upload_report_pdf(id, pdf_buffer)
    
    report.status = "SIGNED"
    report.pdf_url = object_name
    report.signing_type = sign_type
    report.signature_data = signature_base64
    
    # Update worklist status if linked
    if report.worklist_id:
        from app.models.worklist import WorklistItem
        worklist_query = select(WorklistItem).where(WorklistItem.id == report.worklist_id)
        worklist_result = await db.execute(worklist_query)
        worklist_item = worklist_result.scalar_one_or_none()
        if worklist_item:
            worklist_item.status = "REPORTED"
            
    await db.commit()
    
    # Trigger Integration Webhook
    background_tasks.add_task(dispatch_webhook, "REPORT_SIGNED", {
        "report_id": id,
        "study_id": report.study_id,
        "patient_name": patient_name,
        "patient_id": patient_id,
        "pdf_url": object_name,
        "sign_type": sign_type,
        "signed_at": str(datetime.utcnow())
    })
    
    return {"status": "SIGNED", "id": id, "pdf_url": object_name, "sign_type": sign_type}

@router.get("/{id}/pdf")
async def get_report_pdf(
    id: int,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(Report).where(Report.id == id)
    result = await db.execute(query)
    report = result.scalar_one_or_none()
    if not report or not report.pdf_url:
        raise HTTPException(status_code=404, detail="PDF not found or report not signed")
    
    client = Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_USER,
        secret_key=settings.MINIO_PASSWORD,
        secure=False
    )
    
    url = client.presigned_get_object(
        "reports",
        report.pdf_url,
        expires=timedelta(hours=1)
    )
    # dev fix for localhost proxy
    url = url.replace("http://minio:9000/reports/", "/s3-reports/")
    
    return {"pdf_url": url}

@router.delete("/{id}")
@audit_action("REPORT_DELETED", resource_type="report")
async def delete_report(
    id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    query = select(Report).where(Report.id == id)
    result = await db.execute(query)
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    # Reset worklist status if linked
    worklist_id = report.worklist_id
    pdf_url = report.pdf_url
    
    if worklist_id:
        from app.models.worklist import WorklistItem
        worklist_query = select(WorklistItem).where(WorklistItem.id == worklist_id)
        worklist_result = await db.execute(worklist_query)
        worklist_item = worklist_result.scalar_one_or_none()
        if worklist_item:
            worklist_item.status = "NEW"

    # Delete PDF from MinIO if exists
    if pdf_url:
        try:
            client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_USER,
                secret_key=settings.MINIO_PASSWORD,
                secure=False
            )
            client.remove_object("reports", pdf_url)
        except Exception as e:
            print(f"Failed to delete PDF from MinIO: {e}")

    await db.delete(report)
    await db.commit()
    return {"status": "deleted", "id": id}
