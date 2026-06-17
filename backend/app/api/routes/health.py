"""
Health check endpoints.
Kubernetes liveness + readiness probes use these.
"""

from fastapi import APIRouter
from sqlalchemy import text
from app.db.database import AsyncSessionLocal
from app.core.config import settings
import chromadb
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health/live")
async def liveness():
    """
    Liveness probe — is the process alive?
    K8s restarts pod if this fails.
    """
    return {"status": "alive", "app": settings.APP_NAME}


@router.get("/health/ready")
async def readiness():
    """
    Readiness probe — are all dependencies reachable?
    K8s stops sending traffic if this fails (but doesn't restart).
    """
    checks = {}

    # Check PostgreSQL
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception as e:
        checks["postgres"] = f"error: {e}"
        logger.error(f"Postgres readiness check failed: {e}")

    # Check ChromaDB
    try:
        client = chromadb.HttpClient(
            host=settings.CHROMA_HOST,
            port=settings.CHROMA_PORT,
        )
        client.heartbeat()
        checks["chromadb"] = "ok"
    except Exception as e:
        checks["chromadb"] = f"error: {e}"
        logger.error(f"ChromaDB readiness check failed: {e}")

    all_ok = all(v == "ok" for v in checks.values())
    status_code = 200 if all_ok else 503

    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=status_code,
        content={"status": "ready" if all_ok else "not ready", "checks": checks},
    )
