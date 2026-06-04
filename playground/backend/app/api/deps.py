"""Dependency-injection wiring.

The engine is an expensive, stateless singleton (it probes the environment once);
usecases are cheap and constructed per request around that shared engine.
"""

from __future__ import annotations

from functools import lru_cache

from app.core.config import Settings, get_settings
from app.infrastructure.scrapling_engine import ScraplingEngine
from app.usecases.get_system_status import GetSystemStatusUseCase
from app.usecases.run_benchmark import RunBenchmarkUseCase
from app.usecases.run_fetch import RunFetchUseCase
from app.usecases.run_parse import RunParseUseCase


@lru_cache
def get_engine() -> ScraplingEngine:
    """Shared, process-wide engine singleton."""
    return ScraplingEngine(get_settings())


def get_fetch_usecase() -> RunFetchUseCase:
    return RunFetchUseCase(get_engine(), get_settings())


def get_parse_usecase() -> RunParseUseCase:
    return RunParseUseCase(get_engine(), get_settings())


def get_benchmark_usecase() -> RunBenchmarkUseCase:
    return RunBenchmarkUseCase(get_engine(), get_settings())


def get_system_usecase() -> GetSystemStatusUseCase:
    return GetSystemStatusUseCase(get_engine())


def settings_dep() -> Settings:
    return get_settings()
