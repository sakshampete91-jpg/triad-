from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed backend runtime settings loaded strictly from environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "TRIAD — AI Event Planning Command Center"
    app_version: str = "1.0.0"
    environment: Literal["development", "test", "production"] = "development"
    port: int = Field(default=8080, ge=1, le=65535)

    gemini_api_key: str = Field(default="", repr=False)
    gemini_model: str = "gemini-3.6-flash"
    gemini_timeout_seconds: float = Field(default=75.0, ge=5.0, le=180.0)
    gemini_max_retries: int = Field(default=1, ge=0, le=3)

    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_request_bytes: int = Field(default=32768, ge=1024, le=1_048_576)
    max_concurrent_runs: int = Field(default=4, ge=1, le=32)
    max_revision_cycles: int = Field(default=2, ge=0, le=2)
    log_level: str = "INFO"

    def cors_origins_list(self) -> list[str]:
        if (
            self.environment == "production"
            and self.allowed_origins == "http://localhost:5173,http://127.0.0.1:5173"
        ):
            # Single-container Cloud Run serves UI and API on one origin.
            return []
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    def has_gemini_key(self) -> bool:
        key = self.gemini_api_key.strip()
        return bool(key) and key != "YOUR_GEMINI_API_KEY_HERE"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
