"""Usecase: benchmark one URL across multiple fetchers with latency statistics."""

from __future__ import annotations

import statistics
import time

import anyio

from app.core.config import Settings
from app.core.exceptions import PlaygroundError
from app.core.logging import get_logger
from app.domain.entities import FetcherType, HttpMethod
from app.infrastructure.scrapling_engine import human_bytes
from app.interfaces.scraper import ScraperEngine
from app.schemas.benchmark import (
    BenchmarkRequest,
    BenchmarkResult,
    FetcherBenchmark,
    LatencyStats,
)
from app.schemas.fetch import ErrorInfo, FetchRequest

logger = get_logger(__name__)


class _RunOutcome:
    __slots__ = ("ok", "elapsed_ms", "payload", "error")

    def __init__(self) -> None:
        self.ok = False
        self.elapsed_ms = 0.0
        self.payload = 0
        self.error: ErrorInfo | None = None


class RunBenchmarkUseCase:
    def __init__(self, engine: ScraperEngine, settings: Settings) -> None:
        self._engine = engine
        self._settings = settings

    async def execute(self, request: BenchmarkRequest) -> BenchmarkResult:
        runs = min(request.runs, self._settings.max_benchmark_runs)
        if not request.proxy and self._settings.default_proxy:
            request.proxy = self._settings.default_proxy
        overall_start = time.perf_counter()

        rows: list[FetcherBenchmark] = []
        for fetcher in request.fetchers:
            rows.append(await self._benchmark_fetcher(request, fetcher, runs))

        total = round((time.perf_counter() - overall_start) * 1000, 2)
        return BenchmarkResult(success=True, url=request.url, total_elapsed_ms=total, results=rows)

    async def _benchmark_fetcher(
        self, request: BenchmarkRequest, fetcher: FetcherType, runs: int
    ) -> FetcherBenchmark:
        outcomes: list[_RunOutcome] = []
        limiter = anyio.CapacityLimiter(self._settings.max_benchmark_concurrency)

        async def one_run() -> None:
            async with limiter:
                outcomes.append(await self._single(request, fetcher))

        async with anyio.create_task_group() as tg:
            for _ in range(runs):
                tg.start_soon(one_run)

        successes = [o for o in outcomes if o.ok]
        latencies = [o.elapsed_ms for o in successes]
        payloads = [o.payload for o in successes]

        row = FetcherBenchmark(
            fetcher=fetcher,
            runs=runs,
            successes=len(successes),
            failures=runs - len(successes),
            success_rate=round(len(successes) / runs * 100, 1) if runs else 0.0,
            latency=self._stats(latencies),
            avg_payload_bytes=int(statistics.mean(payloads)) if payloads else 0,
            avg_payload_human=human_bytes(int(statistics.mean(payloads))) if payloads else "0 B",
        )
        if not successes:
            # Surface the first error so the UI can explain the empty row.
            row.error = next((o.error for o in outcomes if o.error), None)
        return row

    async def _single(self, request: BenchmarkRequest, fetcher: FetcherType) -> _RunOutcome:
        outcome = _RunOutcome()
        fetch_req = FetchRequest(
            url=request.url,
            fetcher=fetcher,
            method=HttpMethod.GET,
            proxy=request.proxy,
            timeout_ms=min(request.timeout_ms, self._settings.max_timeout_ms),
            browser=request.browser,
        )
        start = time.perf_counter()
        try:
            raw = await self._engine.fetch(fetch_req)
            outcome.ok = True
            outcome.payload = raw.payload_bytes
        except PlaygroundError as exc:
            outcome.error = ErrorInfo(kind=exc.kind, message=exc.message, detail=exc.detail)
        outcome.elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return outcome

    @staticmethod
    def _stats(latencies: list[float]) -> LatencyStats:
        if not latencies:
            return LatencyStats()
        ordered = sorted(latencies)
        idx = max(0, int(round(0.95 * (len(ordered) - 1))))
        return LatencyStats(
            min_ms=round(min(ordered), 2),
            max_ms=round(max(ordered), 2),
            mean_ms=round(statistics.mean(ordered), 2),
            median_ms=round(statistics.median(ordered), 2),
            p95_ms=round(ordered[idx], 2),
        )
