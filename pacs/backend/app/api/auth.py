from fastapi import APIRouter, Depends, Response, Request
from fastapi.responses import RedirectResponse
from app.auth.oidc_handler import CurrentUser, get_current_user
from app.config import settings
import httpx

router = APIRouter(prefix="/auth", tags=["auth"])

@router.get("/login")
async def login(prompt: str = None):
    auth_url = f"{settings.AUTHENTIK_PUBLIC_URL}/application/o/authorize/?client_id=pacs&response_type=code&redirect_uri=https://localhost/api/auth/callback&scope=openid profile email groups"
    if prompt:
        auth_url += f"&prompt={prompt}"
    return RedirectResponse(auth_url)

@router.get("/callback")
async def callback(code: str, response: Response, request: Request):
    token_url = f"{settings.AUTHENTIK_INTERNAL_URL}/application/o/token/"
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": "https://localhost/api/auth/callback",
        "client_id": "pacs",
        "client_secret": "changeme_in_production",
    }
    
    async with httpx.AsyncClient() as client:
        try:
            res = await client.post(token_url, data=data)
            print(f"Token response status: {res.status_code}")
            res.raise_for_status()
            tokens = res.json()
            id_token = tokens.get("id_token")
            
            if not id_token:
                print("No id_token in response")
                return RedirectResponse("/login?error=no_id_token")
                
            print(f"Token exchange successful, setting cookie. Length: {len(id_token)}")
            redirect_res = RedirectResponse("/")
            redirect_res.set_cookie(
                key="pacs_session", 
                value=id_token, 
                httponly=True,
                samesite="lax",
                path="/",
                secure=True
            )
            # Trigger Audit Log for login
            request.state.audit_action = "USER_LOGIN"
            # Note: User info isn't in request.state yet, the middleware handles it if we set it
            # or we can manually log here. Since middleware depends on request.state.user,
            # we should provide some context.
            
            return redirect_res
        except Exception as e:
            print(f"Token exchange failed: {e}")
            if hasattr(e, 'response') and e.response:
                print(f"Response body: {e.response.text}")
            return RedirectResponse("/login?error=token_exchange_failed")

@router.get("/logout")
async def logout_get(response: Response, request: Request):
    response.delete_cookie("pacs_session", path="/")
    response.headers["Clear-Site-Data"] = '"cookies", "storage", "cache"'
    # Redirect to Authentik logout
    logout_url = f"{settings.AUTHENTIK_PUBLIC_URL}/application/o/pacs/end-session/"
    return RedirectResponse(url=logout_url)

@router.post("/logout")
async def logout(response: Response, request: Request):
    request.state.audit_action = "USER_LOGOUT"
    response = Response(content='{"status": "logged out"}', media_type="application/json")
    response.delete_cookie("pacs_session", path="/")
    response.headers["Clear-Site-Data"] = '"cookies", "storage", "cache"'
    return response

@router.get("/me")
async def get_me(user: CurrentUser = Depends(get_current_user)):
    return user
