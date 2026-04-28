from enum import Enum
from fastapi import Depends, HTTPException
from typing import List
from app.auth.oidc_handler import CurrentUser, get_current_user

class Role(str, Enum):
    ADMIN = "pacs_admin"
    CLINICIAN = "clinical_leaf"
    RADIOLOGIST = "lead_radio"
    VIEWER = "pacs_viewer"

def require_roles(*allowed_roles: Role):
    async def role_checker(current_user: CurrentUser = Depends(get_current_user)):
        allowed = [role.value.lower() for role in allowed_roles]
        user_groups = [g.lower() for g in current_user.groups]
        
        if not any(group in allowed for group in user_groups) and not any("admin" in g.lower() for g in user_groups):
            raise HTTPException(status_code=403, detail="Not enough permissions")
        return current_user
    return role_checker
