from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Request
from db import tasks_collection
from config import APP_TIMEZONE
from schemas.schemas_schedule import (
    GenerateScheduleRequest,
    GenerateScheduleResponse,
)
from services.google_calendar import create_calendar_events, get_busy_times
from services.scheduler import (
    build_workday_slots,
    subtract_busy_from_slots,
    schedule_tasks,
)

router = APIRouter(prefix="/schedule", tags=["schedule"])


@router.post("/generate", response_model=GenerateScheduleResponse)
def generate_schedule(request: Request, payload: GenerateScheduleRequest):
    token_data = request.session.get("google_token")
    if not token_data:
        raise HTTPException(status_code=401, detail="Not authenticated with Google")

    task_docs = list(
        tasks_collection.find({"status": "pending"}).sort("createdAt", 1)
    )

    tz = ZoneInfo(APP_TIMEZONE)
    now = datetime.now(tz)
    end = now + timedelta(days=payload.days)

    busy_raw = get_busy_times(
        token_data=token_data,
        time_min=now.isoformat(),
        time_max=end.isoformat(),
        timezone=APP_TIMEZONE,
    )

    busy_intervals = [
        (datetime.fromisoformat(item["start"]), datetime.fromisoformat(item["end"]))
        for item in busy_raw
    ]

    workday_slots = build_workday_slots(payload.days, tz)
    free_slots = subtract_busy_from_slots(workday_slots, busy_intervals)

    blocks, unscheduled = schedule_tasks(task_docs, free_slots)
    create_calendar_events(
        token_data=token_data,
        blocks=blocks,
        timezone=APP_TIMEZONE,
    )

    return {
        "blocks": blocks,
        "unscheduledTaskIds": unscheduled,
    }
