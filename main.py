from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from routes.tasks import router as tasks_router
from routes.schedule import router as schedule_router
from routes.google_auth import router as auth_router
from routes.calendar import router as calendar_router
from config import FRONTEND_ORIGIN, SESSION_SECRET

load_dotenv()

app = FastAPI(title="AI Todo API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
)

app.include_router(tasks_router)
app.include_router(schedule_router)
app.include_router(auth_router)
app.include_router(calendar_router)

@app.get("/")
def root():
    return {"message": "Backend is running"}
