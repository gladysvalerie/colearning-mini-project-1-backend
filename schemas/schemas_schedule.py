from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

class GenerateScheduleRequest(BaseModel):
    days: int = Field(default=3, ge=1, le=7)

class ScheduleBlock(BaseModel):
    taskId: str
    title: str
    start: datetime
    end: datetime

class GenerateScheduleResponse(BaseModel):
    blocks: list[ScheduleBlock]
    unscheduledTaskIds: list[str]