from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field

Priority = Literal["low", "medium", "high"]
Status = Literal["pending", "done"]

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    durationMinutes: int = Field(gt=0, le=1440)
    priority: Priority = "medium"
    dueDate: Optional[datetime] = None
    status: Status = "pending"

class TaskOut(BaseModel):
    id: str
    title: str
    durationMinutes: int
    priority: Priority
    dueDate: Optional[datetime] = None
    status: Status
    createdAt: datetime