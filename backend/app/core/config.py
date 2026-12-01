from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    labsense_app_name: str = Field(default="LabSense")
    labsense_app_version: str = Field(default="1.0.0")
    labsense_env: Literal["development", "production", "test"] = Field(default="development")
    labsense_debug: bool = Field(default=False)
    labsense_log_level: str = Field(default="INFO")

    database_url: str = Field(default="sqlite:///./labsense.db")

    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
    )
    labsense_api_token: str = Field(default="")
    require_auth_in_production: bool = Field(default=True)

    default_data_mode: Literal["demo", "local", "csv"] = Field(default="demo")
    enable_local_collection: bool = Field(default=False)
    local_collection_interval_seconds: int = Field(default=15, ge=5, le=300)
    max_upload_mb: int = Field(default=5, ge=1, le=25)
    telemetry_retention_days: int = Field(default=30, ge=1, le=365)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
