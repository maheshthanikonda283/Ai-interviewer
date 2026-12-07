"""Main FastAPI application entry point for InterviewGenius AI."""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from ai.openai_client import ai_client
from api import analytics_learning, auth, coding, interview, job, resume
from core.config import get_settings
from database.redis_client import redis_store
from database.session import init_db
from websocket import interview_ws

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Real-Time Generative AI Interview Preparation Assistant API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount uploads directory for profile avatars
Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Register REST routers
app.include_router(auth.router)
app.include_router(resume.router)
app.include_router(job.router)
app.include_router(interview.router)
app.include_router(coding.router)
app.include_router(analytics_learning.router)

# Register WebSocket router
app.include_router(interview_ws.router)


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "ai_mode": ai_client.mode,
        "redis_available": redis_store.is_redis_available,
        "environment": settings.ENVIRONMENT,
    }
