from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.database import async_session
from app.models.audit_log import AuditLog
import logging
import functools

logger = logging.getLogger(__name__)

class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        audit_action = getattr(request.state, "audit_action", None)
        if audit_action:
            user = getattr(request.state, "user", None)
            user_id = user.sub if user else None
            user_email = user.email if user else None
            resource_type = getattr(request.state, "audit_resource_type", None)
            resource_id = getattr(request.state, "audit_resource_id", None)
            details = getattr(request.state, "audit_details", None)
            
            try:
                # Needs isolated session context due to async timing post-response
                async with async_session() as session:
                    log_entry = AuditLog(
                        user_id=user_id,
                        user_email=user_email,
                        action=audit_action,
                        resource_type=resource_type,
                        resource_id=resource_id,
                        ip_address=request.client.host if request.client else None,
                        details=details
                    )
                    session.add(log_entry)
                    await session.commit()
            except Exception as e:
                logger.error(f"Failed to save audit log: {e}")
                
        return response

def audit_action(action: str, resource_type: str = None):
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            request: Request = kwargs.get('request')
            if request:
                request.state.audit_action = action
                request.state.audit_resource_type = resource_type
                
                # Heuristic to extract ID from typical REST paths
                if 'id' in kwargs:
                    request.state.audit_resource_id = str(kwargs['id'])
                elif 'orthanc_id' in kwargs:
                    request.state.audit_resource_id = str(kwargs['orthanc_id'])
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator
