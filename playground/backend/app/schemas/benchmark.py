"""Schemas for the performance benchmarking endpoint."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.domain.entities import FetcherType
from app.schemas.fetch import BrowserOptions, ErrorInfo


class BenchmarkRequest(BaseModel):
    """Run the same GET request N times across one or more fetchers."""

    model_config = ConfigDict(extra="forbid")

    url: str = Field(..., min_length=1)
    fetchers: list[FetcherType] = Field(default_factory=lambda: [FetcherType.BASIC])
    runs: int = Field(default=5, ge=1, le=100)
    timeout_ms: int = Field(default=30_000, ge=1_000)
    proxy: str | None = None
    browser: BrowserOptions = Field(default_factory=BrowserOptions)


class LatencyStats(BaseModel):
    """Aggregated latency statistics for one fetcher across all runs."""

    min_ms: float = 0.0
    max_ms: float = 0.0
    mean_ms: float = 0.0
    median_ms: float = 0.0
    p95_ms: float = 0.0


class FetcherBenchmark(BaseModel):
    """Per-fetcher benchmark row."""

    fetcher: FetcherType
    runs: int
    successes: int
    failures: int
    success_rate: float = 0.0
    latency: LatencyStats = Field(default_factory=LatencyStats)
    avg_payload_bytes: int = 0
    avg_payload_human: str = "0 B"
    error: ErrorInfo | None = None  # set if every run failed


class BenchmarkResult(BaseModel):
    success: bool
    url: str
    total_elapsed_ms: float = 0.0
    results: list[FetcherBenchmark] = Field(default_factory=list)
    error: ErrorInfo | None = None
