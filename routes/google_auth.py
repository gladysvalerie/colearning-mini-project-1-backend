from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow
from config import CLIENT_ID, CLIENT_SECRET, GOOGLE_REDIRECT_URI

router = APIRouter(prefix="/auth", tags=["auth"])

SCOPES = [
    "https://www.googleapis.com/auth/calendar.freebusy",
    "https://www.googleapis.com/auth/calendar",
]

def build_flow(state: str | None = None) -> Flow:
    return Flow.from_client_config(
        {
            "web": {
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=SCOPES,
        state=state,
        redirect_uri=GOOGLE_REDIRECT_URI,
    )


@router.get("/login")
def google_login(request: Request):
    if not CLIENT_ID or not CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Google OAuth env vars are missing")

    flow = build_flow()

    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )

    request.session["oauth_state"] = state
    request.session["code_verifier"] = flow.code_verifier

    return RedirectResponse(auth_url)


@router.get("/callback")
def google_callback(request: Request, code: str, state: str):
    saved_state = request.session.get("oauth_state")
    saved_code_verifier = request.session.get("code_verifier")

    if not saved_state or not saved_code_verifier:
        raise HTTPException(status_code=400, detail="Missing OAuth session data")

    if state != saved_state:
        raise HTTPException(status_code=400, detail="Invalid OAuth state")

    flow = build_flow(state=saved_state)
    flow.code_verifier = saved_code_verifier

    flow.fetch_token(code=code)

    credentials = flow.credentials

    request.session["google_token"] = {
        "token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
        "scopes": credentials.scopes,
    }

    return {
        "message": "Google login successful",
        "access_token": credentials.token,
    }
