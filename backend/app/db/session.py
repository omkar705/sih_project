"""Database connectivity and session lifecycle management.

Strictly enforces PostgreSQL connectivity with zero fallback to SQLite or online databases.
"""

import time
from typing import Any, Dict, Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("db")

_engine = None
_session_factory = None


def get_engine():
    """Retrieve or initialize singleton SQLAlchemy engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        logger.info(
            "Initializing PostgreSQL engine (host=%s, port=%s, db=%s)",
            settings.DB_HOST,
            settings.DB_PORT,
            settings.DB_NAME,
        )
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            connect_args={"connect_timeout": 3},
        )
    return _engine


def get_session_factory():
    """Retrieve or initialize singleton sessionmaker."""
    global _session_factory
    if _session_factory is None:
        engine = get_engine()
        _session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return _session_factory


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a managed database session."""
    session_factory = get_session_factory()
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def check_db_connection() -> Dict[str, Any]:
    """Execute a lightweight health verification query against PostgreSQL.
    
    Returns structured health metadata. Never falls back to SQLite.
    """
    settings = get_settings()
    start_time = time.perf_counter()

    try:
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 AS alive;")).fetchone()
            latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
            if result and result[0] == 1:
                return {
                    "status": "healthy",
                    "engine": "postgresql",
                    "host": settings.DB_HOST,
                    "database": settings.DB_NAME,
                    "latency_ms": latency_ms,
                    "offline_verified": True,
                }
            return {
                "status": "degraded",
                "engine": "postgresql",
                "message": "Unexpected query response during health verification",
                "latency_ms": latency_ms,
            }
    except OperationalError as oe:
        logger.warning("PostgreSQL connection check failed (OperationalError): %s", str(oe))
        return {
            "status": "unavailable",
            "engine": "postgresql",
            "host": settings.DB_HOST,
            "port": settings.DB_PORT,
            "database": settings.DB_NAME,
            "error": "Failed to connect to PostgreSQL. Verify Docker container 'btc-intel-postgres' is active.",
        }
    except (ImportError, ModuleNotFoundError) as ie:
        logger.warning("Database driver not installed (%s)", str(ie))
        return {
            "status": "unavailable",
            "engine": "postgresql",
            "host": settings.DB_HOST,
            "port": settings.DB_PORT,
            "database": settings.DB_NAME,
            "error": f"Database driver missing: {ie}. Ensure psycopg2 is installed in container runtime.",
        }
    except SQLAlchemyError as se:
        logger.error("Database query failed (SQLAlchemyError): %s", str(se))
        return {
            "status": "error",
            "engine": "postgresql",
            "error": str(se),
        }
    except Exception as exc:
        logger.error("Unexpected database verification error: %s", str(exc))
        return {
            "status": "error",
            "engine": "postgresql",
            "error": str(exc),
        }
