import httpx
import hmac
import hashlib
import json
from datetime import datetime
from sqlalchemy import select
from app.database import async_session
from app.models.integration import IntegrationConfig, IntegrationLog

async def dispatch_webhook(event_type: str, payload: dict):
    """
    Asynchronously dispatches a webhook event to the configured target URL.
    This should ideally be called from a background task.
    """
    async with async_session() as db:
        query = select(IntegrationConfig).where(IntegrationConfig.name == "WEBHOOK_NOTIFIER")
        result = await db.execute(query)
        config = result.scalar_one_or_none()
        
        if not config or not config.enabled or not config.target_url:
            return

        payload_bytes = json.dumps(payload).encode('utf-8')
        headers = {
            "Content-Type": "application/json",
            "X-PACS-Event": event_type,
            "X-PACS-Timestamp": str(datetime.utcnow())
        }
        
        if config.secret_key:
            signature = hmac.new(
                config.secret_key.encode('utf-8'),
                payload_bytes,
                hashlib.sha256
            ).hexdigest()
            headers["X-PACS-Signature"] = signature

        success = False
        response_data = {}
        error_msg = None
        
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    config.target_url,
                    content=payload_bytes,
                    headers=headers,
                    timeout=10.0
                )
                response_data = {"status_code": resp.status_code, "body": resp.text[:500]}
                success = resp.status_code < 400
        except Exception as e:
            error_msg = str(e)
            
        log = IntegrationLog(
            integration_config_id=config.id,
            event_type=event_type,
            status="SUCCESS" if success else "FAILED",
            request_data=payload,
            response_data=response_data,
            error_message=error_msg
        )
        db.add(log)
        await db.commit()
