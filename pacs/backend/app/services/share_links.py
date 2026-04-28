import jwt
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.report import ShareLink
from app.config import settings

def generate_share_token(study_id: int, expires_in_hours: int = 24) -> str:
    expires_at = datetime.utcnow() + timedelta(hours=expires_in_hours)
    payload = {
        "study_id": study_id,
        "exp": expires_at
    }
    encoded_jwt = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt

async def create_share_link(db: AsyncSession, study_id: int, user_sub: str, expires_in_hours: int = 24, username: str = None, password: str = None):
    token = generate_share_token(study_id, expires_in_hours)
    expires_at = datetime.utcnow() + timedelta(hours=expires_in_hours)
    
    share_link = ShareLink(
        study_id=study_id,
        token=token,
        created_by=user_sub,
        expires_at=expires_at,
        username=username,
        password=password
    )
    db.add(share_link)
    await db.commit()
    return token

async def validate_share_token(db: AsyncSession, token: str, username: str = None, password: str = None):
    from sqlalchemy import select
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        study_id = payload.get("study_id")
    except Exception:
        return None
        
    query = select(ShareLink).where(ShareLink.token == token)
    result = await db.execute(query)
    link = result.scalar_one_or_none()
    
    if not link or link.revoked or link.expires_at < datetime.utcnow():
        return None
        
    if link.username and link.password:
        if link.username != username or link.password != password:
            return None
            
    link.access_count += 1
    await db.commit()
    return study_id
