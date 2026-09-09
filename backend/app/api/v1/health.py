"""Health and diagnostic verification endpoints for Phase 0."""

from datetime import datetime, timezone
from typing import Any, Dict
from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app import __version__
from app.core.config import get_settings
from app.db.session import check_db_connection

router = APIRouter(prefix="/health", tags=["Health & Diagnostics"])


class AppInfo(BaseModel):
    name: str
    version: str
    environment: str
    offline_mode_strict: bool


class HealthCheckResponse(BaseModel):
    status: str
    timestamp: str
    phase: str
    application: AppInfo
    checks: Dict[str, Any]


@router.get(
    "",
    response_model=HealthCheckResponse,
    summary="Complete System Health Verification",
    description="Inspects backend configuration, operational status, and PostgreSQL connectivity.",
)
async def get_system_health(response: Response) -> HealthCheckResponse:
    """Return overall system health check."""
    settings = get_settings()
    db_health = check_db_connection()

    # Determine overall platform status
    overall_status = "healthy"
    if db_health.get("status") != "healthy":
        overall_status = "degraded"
        # We don't fail the entire HTTP check with 500 so frontend/diagnostics can display the degradation
        response.status_code = status.HTTP_200_OK

    return HealthCheckResponse(
        status=overall_status,
        timestamp=datetime.now(timezone.utc).isoformat(),
        phase="Phase 0: Engineering Foundation",
        application=AppInfo(
            name=settings.APP_NAME,
            version=__version__,
            environment=settings.APP_ENV,
            offline_mode_strict=settings.OFFLINE_MODE_STRICT,
        ),
        checks={
            "api": {
                "status": "healthy",
                "host": settings.APP_HOST,
                "port": settings.APP_PORT,
            },
            "database": db_health,
        },
    )


@router.get(
    "/liveness",
    summary="Liveness Probe",
    description="Fast check for container liveness without external checks.",
)
async def get_liveness() -> Dict[str, str]:
    """Fast probe returning alive status."""
    return {"status": "alive"}


@router.get(
    "/readiness",
    summary="Readiness Probe",
    description="Verifies the backend has verified connectivity to PostgreSQL.",
)
async def get_readiness(response: Response) -> Dict[str, Any]:
    """Readiness probe checking database connectivity."""
    db_health = check_db_connection()
    if db_health.get("status") != "healthy":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "reason": "Database is currently unavailable",
            "database": db_health,
        }
    return {
        "status": "ready",
        "database": db_health,
    }
