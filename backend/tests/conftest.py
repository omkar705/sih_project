"""Shared fixtures for backend test suite."""

import os
import pytest
from starlette.testclient import TestClient

# Force testing environment before loading application
os.environ["APP_ENV"] = "testing"
os.environ["DEBUG"] = "false"
os.environ["OFFLINE_MODE_STRICT"] = "true"
os.environ.setdefault("DB_HOST", "postgres")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_USER", "btc_intel_user")
os.environ.setdefault("DB_PASSWORD", "btc_intel_dev_password_2026")
os.environ.setdefault("DB_NAME", "btc_intel_db")
os.environ.setdefault("APP_SECRET_KEY", "test_secret_key_fixed_length_for_testing_purposes")

from app.main import app
from app.core.config import get_settings


@pytest.fixture(autouse=True)
def clear_settings_cache():
    """Clear settings lru_cache between test variations."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def client():
    """Synchronous test client for FastAPI application."""
    with TestClient(app) as test_client:
        yield test_client
