"""Main FastAPI application entry point.

Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform.
SIH 26146 — NTRO
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import __version__
from app.core.config import get_settings
from app.core.logging import setup_logging, get_logger
from app.core.errors import (
    PlatformError,
    http_exception_handler,
    validation_exception_handler,
    platform_exception_handler,
    generic_exception_handler,
)
from app.core.security_headers import SecurityHeadersMiddleware
from app.api.v1.router import api_v1_router

# Setup structured logger
settings = get_settings()
setup_logging(log_level=settings.LOG_LEVEL, log_format=settings.LOG_FORMAT)
logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle events management."""
    logger.info("==================================================================")
    logger.info("Starting: %s (v%s)", settings.APP_NAME, __version__)
    logger.info("Environment: %s | Debug: %s", settings.APP_ENV, settings.DEBUG)
    logger.info("Host Binding: %s:%s", settings.APP_HOST, settings.APP_PORT)
    logger.info("Offline-First Mode: STRICT (%s)", settings.OFFLINE_MODE_STRICT)
    logger.info("PostgreSQL Host: %s:%s (Database: %s)", settings.DB_HOST, settings.DB_PORT, settings.DB_NAME)
    logger.info("Allowed CORS Origins: %s", settings.cors_origins_list)
    logger.info("==================================================================")
    yield
    logger.info("Shutting down %s cleanly.", settings.APP_NAME)


def create_app() -> FastAPI:
    """Instantiate and configure FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform. "
            "Ingests transaction and network telemetry, builds intelligence graphs, "
            "and generates explainable investigative leads under strict air-gapped conditions."
        ),
        version=__version__,
        docs_url="/docs" if settings.APP_ENV == "development" else None,
        redoc_url="/redoc" if settings.APP_ENV == "development" else None,
        openapi_url="/openapi.json" if settings.APP_ENV == "development" else None,
        lifespan=lifespan,
    )

    # Defensive Security Headers Middleware
    app.add_middleware(SecurityHeadersMiddleware)

    # CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Exception Handlers
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(PlatformError, platform_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    # Register API Routers
    app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)

    @app.get("/", tags=["Root"])
    async def root_info():
        """Root status route."""
        return {
            "platform": settings.APP_NAME,
            "version": __version__,
            "phase": "Phase 0 - Engineering Foundation",
            "release_stage": "Phase 13 - Hardened Production Release",
            "environment": settings.APP_ENV,
            "offline_mode": settings.OFFLINE_MODE_STRICT,
            "endpoints": {
                "health": f"{settings.API_V1_PREFIX}/health",
                "liveness": f"{settings.API_V1_PREFIX}/health/liveness",
                "readiness": f"{settings.API_V1_PREFIX}/health/readiness",
                "docs": "/docs" if settings.APP_ENV == "development" else "disabled",
            },
        }

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.DEBUG and settings.APP_ENV == "development",
    )
