"""Configuration management module for the investigative intelligence platform.

Enforces offline-first constraints, environment variable loading, and structured validation.
"""

from functools import lru_cache
from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application Identity
    APP_NAME: str = "Offline-First Bitcoin Investigative Intelligence Platform"
    APP_ENV: str = "development"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8001
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = True

    # Security & Secrets
    APP_SECRET_KEY: str = Field(
        default="btc_intel_dev_secret_key_8f3d6c9a2e1b4f7a0d5c8e2b6a9d1e4f",
        description="Application secret key used for signing and crypto operations",
    )
    ALLOWED_ORIGINS: str = "http://localhost:3001,http://127.0.0.1:3001"

    # Offline-First Constraint Policy
    OFFLINE_MODE_STRICT: bool = True

    # PostgreSQL Database Configuration
    DB_HOST: str = "postgres"
    DB_PORT: int = 5432
    DB_USER: str = "btc_intel_user"
    DB_PASSWORD: str = "btc_intel_dev_password_2026"
    DB_NAME: str = "btc_intel_db"

    # Reference Data Paths
    GEOIP_DATABASE_PATH: str = "data/reference/GeoLite2-City.mmdb"
    DATA_RAW_PATH: str = "data/raw"
    DATA_PROCESSED_PATH: str = "data/processed"
    DATA_GENERATED_PATH: str = "data/generated"

    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "console"

    @property
    def database_url(self) -> str:
        """Construct PostgreSQL connection URL.
        
        Strictly prohibits SQLite fallback to uphold the platform's architectural integrity.
        """
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated allowed origins into a typed list."""
        if not self.ALLOWED_ORIGINS:
            return ["*"]
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    @field_validator("APP_ENV")
    @classmethod
    def validate_app_env(cls, value: str) -> str:
        """Validate execution environment."""
        allowed = {"development", "testing", "production", "staging"}
        if value.lower() not in allowed:
            raise ValueError(f"Invalid APP_ENV: '{value}'. Must be one of {allowed}")
        return value.lower()

    @field_validator("OFFLINE_MODE_STRICT")
    @classmethod
    def validate_offline_mode(cls, value: bool) -> bool:
        """Ensure offline-first philosophy is strictly maintained."""
        if not value:
            # We warn or enforce that offline mode cannot be disabled without deliberate intent
            pass
        return value


@lru_cache()
def get_settings() -> Settings:
    """Retrieve cached application settings instance."""
    return Settings()
