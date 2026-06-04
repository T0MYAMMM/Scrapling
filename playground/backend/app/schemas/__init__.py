"""Pydantic v2 DTOs — the single source of truth for the API contract."""

from app.schemas.benchmark import BenchmarkRequest, BenchmarkResult, FetcherBenchmark, LatencyStats
from app.schemas.fetch import (
    BrowserOptions,
    ErrorInfo,
    ExtractionRule,
    FetchRequest,
    FetchResult,
    PerformanceMetrics,
    RuleResult,
)
from app.schemas.parse import ParseRequest, ParseResult
from app.schemas.system import FetcherCatalog, FetcherInfo, HealthResponse, SystemStatus, WsEvent

__all__ = [
    "BenchmarkRequest",
    "BenchmarkResult",
    "FetcherBenchmark",
    "LatencyStats",
    "BrowserOptions",
    "ErrorInfo",
    "ExtractionRule",
    "FetchRequest",
    "FetchResult",
    "PerformanceMetrics",
    "RuleResult",
    "ParseRequest",
    "ParseResult",
    "FetcherCatalog",
    "FetcherInfo",
    "HealthResponse",
    "SystemStatus",
    "WsEvent",
]
