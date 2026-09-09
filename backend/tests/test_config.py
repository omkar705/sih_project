"""Unit tests for configuration loading and validation."""

import pytest
from pydantic import ValidationError
from app.core.config import Settings


def test_settings_load_defaults():
    """Verify default configuration attributes load with valid values."""
    settings = Settings()
    assert settings.APP_NAME == "Offline-First Bitcoin Investigative Intelligence Platform"
    assert settings.OFFLINE_MODE_STRICT is True
    assert "postgresql://" in settings.database_url
    assert "sqlite" not in settings.database_url.lower()


def test_database_url_composition():
    """Ensure database URL is strictly constructed for PostgreSQL without silent fallback."""
    settings = Settings(
        DB_HOST="custom-postgres-host",
        DB_PORT=5434,
        DB_USER="custom_user",
        DB_PASSWORD="custom_password",
        DB_NAME="custom_db",
    )
    expected_url = "postgresql://custom_user:custom_password@custom-postgres-host:5434/custom_db"
    assert settings.database_url == expected_url


def test_cors_origins_parsing():
    """Ensure CORS origins string is split cleanly into a list."""
    settings = Settings(ALLOWED_ORIGINS="http://localhost:3001, http://127.0.0.1:3001, https://custom.local")
    origins = settings.cors_origins_list
    assert len(origins) == 3
    assert "http://localhost:3001" in origins
    assert "http://127.0.0.1:3001" in origins
    assert "https://custom.local" in origins


def test_invalid_app_env_rejected():
    """Ensure arbitrary invalid environment strings are rejected."""
    with pytest.raises(ValidationError):
        Settings(APP_ENV="unsupported_environment")
