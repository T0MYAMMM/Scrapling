"""Usecase: execute a single fetch and (optionally) apply inline extraction rules."""

from __future__ import annotations

import time

from app.core.config import Settings
from app.core.exceptions import ErrorKind, PlaygroundError
from app.core.logging import get_logger
from app.infrastructure.scrapling_engine import human_bytes
from app.interfaces.scraper import RawResponse, ScraperEngine
from app.schemas.fetch import (
    ErrorInfo,
    FetchRequest,
    FetchResult,
    PerformanceMetrics,
)

logger = get_logger(__name__)


class RunFetchUseCase:
    """Run one fetch, capture metrics, and apply any inline rules."""

    def __init__(self, engine: ScraperEngine, settings: Settings) -> None:
        self._engine = engine
        self._settings = settings

    async def execute(self, request: FetchRequest) -> FetchResult:
        # Clamp timeout to the configured safety ceiling.
        request.timeout_ms = min(request.timeout_ms, self._settings.max_timeout_ms)
        # Apply the environment's fallback proxy if the request did not set one.
        if not request.proxy and self._settings.default_proxy:
            request.proxy = self._settings.default_proxy
        if len(request.rules) > self._settings.max_extraction_rules:
            return FetchResult(
                success=False,
                error=ErrorInfo(
                    kind=ErrorKind.INVALID_REQUEST,
                    message=f"Too many extraction rules (max {self._settings.max_extraction_rules}).",
                ),
            )

        start = time.perf_counter()
        try:
            raw = await self._engine.fetch(request)
        except PlaygroundError as exc:
            logger.info("Fetch failed [%s]: %s", exc.kind.value, exc.message)
            return FetchResult(
                success=False,
                error=ErrorInfo(kind=exc.kind, message=exc.message, detail=exc.detail),
            )
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)

        return self._build_result(raw, request, elapsed_ms)

    def _build_result(
        self, raw: RawResponse, request: FetchRequest, elapsed_ms: float
    ) -> FetchResult:
        rules = self._engine.apply_rules(raw.selector, request.rules) if request.rules else []

        html = raw.html
        truncated = False
        cap = self._settings.max_response_chars
        if cap and len(html) > cap:
            html = html[:cap]
            truncated = True

        metrics = PerformanceMetrics(
            elapsed_ms=elapsed_ms,
            payload_bytes=raw.payload_bytes,
            payload_human=human_bytes(raw.payload_bytes),
            fetcher=request.fetcher,
            anti_bot_status=raw.anti_bot_status,
            used_proxy=raw.used_proxy,
        )

        return FetchResult(
            success=True,
            status=raw.status,
            reason=raw.reason,
            url=raw.url,
            final_url=raw.final_url,
            method=raw.method,
            encoding=raw.encoding,
            headers=raw.headers,
            request_headers=raw.request_headers,
            cookies=raw.cookies,
            history=raw.history,
            html=html,
            html_truncated=truncated,
            metrics=metrics,
            rules=rules,
        )
