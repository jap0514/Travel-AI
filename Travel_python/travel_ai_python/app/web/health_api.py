import httpx
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.config.settings import settings


router = APIRouter()


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "travel-ai-python",
        "version": "1.0.0",
    }


@router.get("/health/ready")
async def readiness():
    checks = {}

    try:
        from app.utils.redis_client import redis_client
        redis_client.ping()
        checks["redis"] = "up"
    except Exception as exc:
        checks["redis"] = f"down: {type(exc).__name__}"

    try:
        qdrant_url = f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}/collections"
        async with httpx.AsyncClient(timeout=2) as client:
            response = await client.get(qdrant_url)
            response.raise_for_status()
        checks["qdrant"] = "up"
    except Exception as exc:
        checks["qdrant"] = f"down: {type(exc).__name__}"

    ready = all(value == "up" for value in checks.values())
    return JSONResponse(
        status_code=200 if ready else 503,
        content={
            "status": "ready" if ready else "not_ready",
            "service": "travel-ai-python",
            "checks": checks,
        },
    )
