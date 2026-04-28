import httpx
import logging
from typing import Dict, Any
import asyncio
from app.config import settings

logger = logging.getLogger(__name__)

async def publish_webhook(event_type: str, payload: Dict[str, Any], max_retries=3):
    webhook_url = getattr(settings, "WEBHOOK_URL", None)
    webhook_secret = getattr(settings, "WEBHOOK_SECRET", "")
    
    if not webhook_url:
        logger.debug(f"Event {event_type} not published: No WEBHOOK_URL configured")
        return
        
    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Event": event_type,
        "X-Webhook-Secret": webhook_secret
    }
    
    data = {
        "event": event_type,
        "payload": payload
    }
    
    async with httpx.AsyncClient() as client:
        for attempt in range(max_retries):
            try:
                response = await client.post(webhook_url, json=data, headers=headers)
                response.raise_for_status()
                logger.info(f"Successfully published webhook for {event_type}")
                return
            except Exception as e:
                logger.warning(f"Webhook attempt {attempt+1} failed for {event_type}: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt) # Exponential backoff
                else:
                    logger.error(f"Failed to publish webhook for {event_type} after {max_retries} attempts.")
