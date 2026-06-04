"""Schemas for system/health/catalog endpoints and WebSocket events."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.domain.entities import FetcherType, HttpMethod


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str = "scrapling-playground-backend"
    version: str


class ResourceUsage(BaseModel):
    cpu_percent: float = 0.0
    cpu_cores: int = 0
    memory_percent: float = 0.0
    memory_used_mb: float = 0.0
    memory_total_mb: float = 0.0


class SystemStatus(BaseModel):
    """Dashboard payload: worker health, Scrapling availability, host metrics."""

    worker_online: bool = True
    scrapling_version: str | None = None
    scrapling_installed: bool = False
    fetchers_available: dict[FetcherType, bool] = Field(default_factory=dict)
    resources: ResourceUsage = Field(default_factory=ResourceUsage)
    notes: list[str] = Field(default_factory=list)


class FetcherInfo(BaseModel):
    """Catalog entry describing one fetcher for the UI."""

    type: FetcherType
    label: str
    engine: str
    description: str
    is_browser: bool
    available: bool
    methods: list[HttpMethod] = Field(default_factory=list)


class FetcherCatalog(BaseModel):
    fetchers: list[FetcherInfo] = Field(default_factory=list)


class WsEvent(BaseModel):
    """A single frame streamed over the fetch WebSocket."""

    event: Literal["log", "progress", "result", "error"]
    data: Any = None
