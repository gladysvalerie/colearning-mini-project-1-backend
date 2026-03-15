from datetime import datetime
from bson import ObjectId
from fastapi import APIRouter, HTTPException
from db import tasks_collection
from models.models import TaskCreate, TaskOut

router = APIRouter(prefix="/tasks", tags=["tasks"])

def serialize_task(doc) -> TaskOut:
    return TaskOut(
        id=str(doc["_id"]),
        title=doc["title"],
        durationMinutes=doc["durationMinutes"],
        priority=doc["priority"],
        dueDate=doc.get("dueDate"),
        status=doc["status"],
        createdAt=doc["createdAt"],
    )

@router.get("", response_model=list[TaskOut])
def get_tasks():
    docs = tasks_collection.find().sort("createdAt", -1)
    return [serialize_task(doc) for doc in docs]

@router.post("", response_model=TaskOut, status_code=201)
def create_task(task: TaskCreate):
    doc = {
        "title": task.title,
        "durationMinutes": task.durationMinutes,
        "priority": task.priority,
        "dueDate": task.dueDate,
        "status": task.status,
        "createdAt": datetime.utcnow(),
    }
    result = tasks_collection.insert_one(doc)
    saved = tasks_collection.find_one({"_id": result.inserted_id})
    return serialize_task(saved)

@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: str):
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task id")

    result = tasks_collection.delete_one({"_id": ObjectId(task_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")