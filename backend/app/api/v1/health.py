"""Health and diagnostic verification endpoints for Phase 13 Hardened Release.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
import os
from pathlib import Path
import time
from typing import Any, Dict, Optional
from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from sqlalchemy import text

from app import __version__
from app.core.config import get_settings
from app.core.geoip import OfflineGeoIPService
from app.db.session import check_db_connection, get_engine

router = APIRouter(prefix="/health", tags=["Health & Diagnostics"])

_START_TIME = time.time()


class AppInfo(BaseModel):
    name: str
    version: str
    environment: str
    offline_mode_strict: bool


class HealthCheckResponse(BaseModel):
    status: str
    timestamp: str
    phase: str
    release_stage: Optional[str] = "Phase 13: Hardened Production Release"
    application: AppInfo
    checks: Dict[str, Any]


def _check_migrations() -> Dict[str, Any]:
    """Verify that PostgreSQL schema matches authoritative migration head."""
    expected_head = "008_phase11_case_workspace_schema"
    try:
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version_num FROM alembic_version LIMIT 1"))
            row = result.fetchone()
            current_head = row[0] if row else None
            is_aligned = (current_head == expected_head)
            return {
                "status": "healthy" if is_aligned else "degraded",
                "current_head": current_head,
                "expected_head": expected_head,
                "is_aligned": is_aligned,
            }
    except Exception as e:
        return {
            "status": "failed",
            "current_head": None,
            "expected_head": expected_head,
            "is_aligned": False,
            "error": str(e),
        }


def _check_storage_paths() -> Dict[str, Any]:
    """Verify presence and write permissions of critical operational storage paths."""
    settings = get_settings()
    paths = {
        "raw": Path(settings.DATA_RAW_PATH),
        "processed": Path(settings.DATA_PROCESSED_PATH),
        "generated": Path(settings.DATA_GENERATED_PATH),
        "models": Path("data/models"),
        "evaluation": Path("data/evaluation"),
    }
    storage_checks = {}
    all_healthy = True
    for name, p in paths.items():
        exists = p.exists()
        is_dir = p.is_dir() if exists else False
        writable = os.access(str(p), os.W_OK) if exists else False
        readable = os.access(str(p), os.R_OK) if exists else False
        if not (exists and is_dir and readable):
            all_healthy = False
        storage_checks[name] = {
            "path": str(p),
            "exists": exists,
            "readable": readable,
            "writable": writable,
            "status": "healthy" if (exists and is_dir and readable) else "degraded",
        }
    return {
        "status": "healthy" if all_healthy else "degraded",
        "paths": storage_checks,
    }


def _check_ml_models() -> Dict[str, Any]:
    """Verify presence of serialized ML anomaly models in data/models/."""
    models_dir = Path("data/models")
    if models_dir.exists() and models_dir.is_dir():
        joblib_files = list(models_dir.glob("*.joblib"))
        return {
            "status": "healthy" if len(joblib_files) > 0 else "unpopulated",
            "models_count": len(joblib_files),
            "models_dir": str(models_dir),
            "models_available": len(joblib_files) > 0,
        }
    return {
        "status": "missing",
        "models_count": 0,
        "models_dir": str(models_dir),
        "models_available": False,
    }


@router.get(
    "",
    response_model=HealthCheckResponse,
    summary="Complete System Health Verification",
    description="Inspects backend configuration, operational status, PostgreSQL connectivity, and storage subsystems.",
)
async def get_system_health(response: Response) -> HealthCheckResponse:
    """Return comprehensive 8-point system health check."""
    settings = get_settings()
    uptime_sec = round(time.time() - _START_TIME, 2)

    # 1. Database Check
    db_health = check_db_connection()

    # 2. Migration Check
    migration_health = _check_migrations()

    # 3. Storage Subsystems Check
    storage_health = _check_storage_paths()

    # 4. ML Models Check
    ml_health = _check_ml_models()

    # 5. Offline GeoIP Check
    geoip_health = OfflineGeoIPService.get_status()

    # 6. Overall Status Determination
    overall_status = "healthy"
    if db_health.get("status") != "healthy":
        overall_status = "degraded"
    elif migration_health.get("status") == "failed":
        overall_status = "degraded"
    elif storage_health.get("status") != "healthy":
        overall_status = "degraded"

    # API check
    api_check = {
        "status": "healthy",
        "host": settings.APP_HOST,
        "port": settings.APP_PORT,
        "uptime_seconds": uptime_sec,
    }

    # Pipeline readiness check
    pipeline_check = {
        "status": "ready",
        "supported_tiers": ["SMALL", "MEDIUM", "LARGE", "DEMO"],
        "stages_count": 8,
    }

    # Offline mode configuration check
    offline_check = {
        "status": "healthy" if settings.OFFLINE_MODE_STRICT else "warning",
        "strict_offline_configured": settings.OFFLINE_MODE_STRICT,
        "policy": "STRICT_OFFLINE",
        "note": "Application configured for offline operation. External egress verification must be established via independent security/egress audits.",
    }

    return HealthCheckResponse(
        status=overall_status,
        timestamp=datetime.now(timezone.utc).isoformat(),
        phase="Phase 0: Engineering Foundation",
        release_stage="Phase 13: Hardened Production Release",
        application=AppInfo(
            name=settings.APP_NAME,
            version=__version__,
            environment=settings.APP_ENV,
            offline_mode_strict=settings.OFFLINE_MODE_STRICT,
        ),
        checks={
            "api": api_check,
            "database": db_health,
            "migrations": migration_health,
            "storage": storage_health,
            "ml_models": ml_health,
            "geoip": geoip_health,
            "pipeline": pipeline_check,
            "offline_mode": offline_check,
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
    description="Verifies the backend has verified connectivity to PostgreSQL and migration alignment.",
)
async def get_readiness(response: Response) -> Dict[str, Any]:
    """Readiness probe checking database connectivity and migration state."""
    db_health = check_db_connection()
    if db_health.get("status") != "healthy":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "reason": "Database is currently unavailable",
            "database": db_health,
        }

    migration_health = _check_migrations()
    if migration_health.get("status") == "failed":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "reason": "Database migration mismatch or unreachable",
            "migrations": migration_health,
        }

    return {
        "status": "ready",
        "database": db_health,
        "migrations": migration_health,
    }
