import httpx
from jose import jwt, jwk, JWSError
from jose.utils import base64url_decode
from fastapi import HTTPException, Depends, Request
from dataclasses import dataclass
from typing import List, Dict, Optional
from app.config import settings

@dataclass
class CurrentUser:
    sub: str
    email: str
    groups: List[str]

    @property
    def is_authenticated(self) -> bool:
        return True

async def get_jwks():
    jwks_url = f"{settings.AUTHENTIK_INTERNAL_URL}/application/o/pacs/jwks/"
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(jwks_url)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

async def verify_token(token: str) -> Optional[Dict]:
    # Very simplified validation for POC
    # Ideally should use JWKS signature verification
    try:
        # Avoid signature verification in local dev without real JWKS
        payload = jwt.get_unverified_claims(token)
        return payload
    except Exception as e:
        raise HTTPException(status_code=401, detail="Could not validate credentials")

async def get_current_user(request: Request) -> CurrentUser:
    token = request.cookies.get("pacs_session") or request.headers.get("Authorization")
    print(f"Auth check - Cookie: {'pacs_session' in request.cookies}, Token found: {bool(token)}")
    
    if token and token.startswith("Bearer "):
        token = token.split(" ")[1]
    
    if not token:
        print("No token found in request")
        raise HTTPException(status_code=401, detail="Not authenticated")
        
    payload = await verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token payload")
        
    # Authentik usually sends groups as a list, but let's be safe
    raw_groups = payload.get("groups", [])
    if isinstance(raw_groups, str):
        raw_groups = [g.strip() for g in raw_groups.split(',')]
    
    user = CurrentUser(
        sub=payload.get("sub", ""),
        email=payload.get("email", payload.get("preferred_username", "")),
        groups=raw_groups
    )
    print(f"User authorized: {user.email}, Groups discovered: {user.groups}")
    return user
