from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Request
from config import APP_TIMEZONE
from services.google_calendar import get_busy_times

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("/busy")
def calendar_busy(request: Request, days: int = 3):
    token_data = request.session.get("google_token")

    if not token_data:
        raise HTTPException(status_code=401, detail="Not authenticated with Google")

    if days < 1 or days > 7:
        raise HTTPException(status_code=400, detail="days must be between 1 and 7")

    tz = ZoneInfo(APP_TIMEZONE)
    now = datetime.now(tz)
    end = now + timedelta(days=days)

    busy = get_busy_times(
        token_data=token_data,
        time_min=now.isoformat(),
        time_max=end.isoformat(),
        timezone=APP_TIMEZONE,
    )

    return {"busy": busy}
