from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
import httpx

from app.database import get_db
from app.auth.oidc_handler import get_current_user, CurrentUser
from app.models.integration import IntegrationConfig, IntegrationLog

router = APIRouter(prefix="/integrations", tags=["integrations"])

class IntegrationUpdate(BaseModel):
    enabled: Optional[bool] = None
    target_url: Optional[str] = None
    secret_key: Optional[str] = None
    config_data: Optional[dict] = None

@router.get("/configs")
async def get_configs(db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    # Initialize default config if not exists
    query = select(IntegrationConfig).where(IntegrationConfig.name == "WEBHOOK_NOTIFIER")
    result = await db.execute(query)
    config = result.scalar_one_or_none()
    
    if not config:
        config = IntegrationConfig(
            name="WEBHOOK_NOTIFIER",
            description="Outgoing REST Webhooks for Study & Report events",
            enabled=False
        )
        db.add(config)
        await db.commit()
        await db.refresh(config)
        
    return config

@router.patch("/configs/{config_id}")
async def update_config(
    config_id: int, 
    data: dict, 
    db: AsyncSession = Depends(get_db), 
    user: CurrentUser = Depends(get_current_user)
):
    query = update(IntegrationConfig).where(IntegrationConfig.id == config_id).values(**data)
    await db.execute(query)
    await db.commit()
    return {"status": "updated"}

@router.get("/logs")
async def get_logs(db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    query = select(IntegrationLog).order_by(IntegrationLog.executed_at.desc()).limit(50)
    result = await db.execute(query)
    return result.scalars().all()

@router.post("/test/{config_id}")
async def test_connection(
    config_id: int, 
    db: AsyncSession = Depends(get_db), 
    user: CurrentUser = Depends(get_current_user)
):
    config = await db.get(IntegrationConfig, config_id)
    if not config or not config.target_url:
        raise HTTPException(status_code=400, detail="Target URL not configured")
        
    start_time = datetime.utcnow()
    success = False
    response_data = {}
    error_msg = None
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                config.target_url, 
                json={"event": "TEST_CONNECTION", "timestamp": str(start_time)},
                timeout=5.0
            )
            response_data = {"status_code": resp.status_code, "body": resp.text[:200]}
            success = resp.status_code < 400
    except Exception as e:
        error_msg = str(e)
        
    log = IntegrationLog(
        integration_config_id=config_id,
        event_type="TEST_CONNECTION",
        status="SUCCESS" if success else "FAILED",
        request_data={"url": config.target_url},
        response_data=response_data,
        error_message=error_msg
    )
    db.add(log)
    await db.commit()
    
    if not success:
        raise HTTPException(status_code=502, detail=f"Connection failed: {error_msg or response_data}")
        
    return {"status": "success", "response": response_data}
