"""Application-level error handling and exception formatting.

Ensures:
- Consistent JSON error response structures.
- Leak-free diagnostics (no database passwords, secrets, or internal server paths leaked).
- Suppression of raw tracebacks in production with correlation ID tracking.
"""

import uuid
import traceback
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("errors")


class PlatformError(Exception):
    """Base exception for platform-specific domain errors."""

    def __init__(self, message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class DatabaseConnectionError(PlatformError):
    """Raised when PostgreSQL connection fails without falling back to local files."""

    def __init__(self, message: str = "PostgreSQL service is unavailable."):
        super().__init__(message, status_code=status.HTTP_503_SERVICE_UNAVAILABLE)


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Handle standard HTTP exceptions with structured response."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "type": "HTTPException",
                "status_code": exc.status_code,
                "message": exc.detail,
                "path": str(request.url.path),
            }
        },
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle input validation failures cleanly."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "type": "ValidationError",
                "status_code": status.HTTP_422_UNPROCESSABLE_ENTITY,
                "message": "Request validation failed",
                "details": exc.errors(),
                "path": str(request.url.path),
            }
        },
    )


async def platform_exception_handler(request: Request, exc: PlatformError) -> JSONResponse:
    """Handle custom platform exceptions."""
    error_id = str(uuid.uuid4())
    logger.error("Platform error [%s] on %s: %s", error_id, request.url.path, exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "type": exc.__class__.__name__,
                "status_code": exc.status_code,
                "message": exc.message,
                "error_id": error_id,
                "path": str(request.url.path),
            }
        },
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all for unhandled exceptions, hiding stack traces in non-development environments."""
    error_id = str(uuid.uuid4())
    settings = get_settings()

    logger.error(
        "Unhandled system exception [%s] on %s: %s\n%s",
        error_id,
        request.url.path,
        str(exc),
        traceback.format_exc(),
    )

    error_payload = {
        "type": "InternalServerError",
        "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "message": "An unexpected internal server error occurred. Please reference the error ID.",
        "error_id": error_id,
        "path": str(request.url.path),
    }

    if settings.DEBUG and settings.APP_ENV == "development":
        error_payload["debug_detail"] = str(exc)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": error_payload},
    )
