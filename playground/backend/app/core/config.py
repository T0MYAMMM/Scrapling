"""Application settings, loaded from the environment via pydantic-settings."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application configuration.

    Values are read from environment variables (and an optional ``.env`` file).
    Everything has a sane default so the service boots with zero configuration.
    """

    model_config = SettingsConfigDict(
        env_prefix="PLAYGROUND_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- service ---------------------------------------------------------
    app_name: str = "Scrapling Testing Playground API"
    debug: bool = False
    log_level: str = Field(default="INFO", description="Root log level")

    # --- HTTP / CORS -----------------------------------------------------
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = Field(
        default_factory=lambda: ["*"],
        description="Allowed CORS origins for the Reflex frontend.",
    )

    # --- proxy ------------------------------------------------------------
    default_proxy: str | None = Field(
        default=None,
        description="Fallback proxy applied when a request specifies none.",
    )

    # --- engine limits (safety rails for an open playground) -------------
    max_timeout_ms: int = Field(default=120_000, ge=1_000)
    default_timeout_ms: int = Field(default=30_000, ge=1_000)
    max_benchmark_runs: int = Field(default=25, ge=1)
    max_benchmark_concurrency: int = Field(default=4, ge=1)
    max_extraction_rules: int = Field(default=50, ge=1)
    # How much HTML to ship back to the UI by default (chars). 0 = unlimited.
    max_response_chars: int = Field(default=500_000, ge=0)

    @property
    def numeric_log_level(self) -> int:
        import logging

        return logging.getLevelName(self.log_level.upper())  # type: ignore[return-value]


@lru_cache
def get_settings() -> Settings:
    """Return a cached ``Settings`` singleton."""
    return Settings()
