import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.rate_limit import RateLimitMiddleware
from app.database.base import Base
from app.database.session import engine
import app.models  # noqa: F401
from app.routers import auth, chat, discovery, moderation, notifications, profiles, subscriptions


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(os.path.join(settings.UPLOAD_DIR, "photos"), exist_ok=True)
    os.makedirs(os.path.join(settings.UPLOAD_DIR, "receipts"), exist_ok=True)
    os.makedirs(os.path.join(settings.UPLOAD_DIR, "voice"), exist_ok=True)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth.router)
app.include_router(profiles.router)
app.include_router(discovery.router)
app.include_router(chat.router)
app.include_router(notifications.router)
app.include_router(subscriptions.router)
app.include_router(moderation.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}
