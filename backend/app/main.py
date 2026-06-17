"""
SmartDoc AI — Enterprise Knowledge Assistant
FastAPI backend with SSE streaming responses
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.core.logging_config import setup_logging
from app.db.database import create_tables
from app.api.routes import chat, documents, health, sessions

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("SmartDoc AI starting up...")
    await create_tables()
    logger.info("Database tables ready")
    yield
    logger.info("SmartDoc AI shutting down...")


app = FastAPI(
    title="SmartDoc AI",
    description="Enterprise Knowledge Assistant with Streaming AI Responses",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

app.include_router(health.router,    prefix="/api/v1", tags=["Health"])
app.include_router(chat.router,      prefix="/api/v1", tags=["Chat"])
app.include_router(documents.router, prefix="/api/v1", tags=["Documents"])
app.include_router(sessions.router,  prefix="/api/v1", tags=["Sessions"])


@app.get("/")
async def root():
    return {"app": "SmartDoc AI", "version": "1.0.0", "status": "running"}
