from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.interview import router as interview_router
from app.api.tts import router as tts_router
from app.core.config import settings
from app.services.email_scheduler import scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    try:
        yield
    finally:
        scheduler.shutdown(wait=True)

app = FastAPI(lifespan=lifespan)

frontend_url = urlsplit(settings.FRONTEND_URL)
if frontend_url.scheme not in {"http", "https"} or not frontend_url.netloc:
    raise ValueError("FRONTEND_URL must be an absolute HTTP or HTTPS URL")
frontend_origin = f"{frontend_url.scheme}://{frontend_url.netloc}"

app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(interview_router)
app.include_router(tts_router)

app.mount(
    "/",
    StaticFiles(
        directory=Path(__file__).resolve().parent.parent / "static",
        html=True,
    ),
    name="static"
)