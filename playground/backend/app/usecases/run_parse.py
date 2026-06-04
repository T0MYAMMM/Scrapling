"""Usecase: parse a raw HTML document with a set of extraction rules."""

from __future__ import annotations

import time

from app.core.config import Settings
from app.core.exceptions import ErrorKind, PlaygroundError
from app.core.logging import get_logger
from app.interfaces.scraper import ScraperEngine
from app.schemas.fetch import ErrorInfo
from app.schemas.parse import ParseRequest, ParseResult

logger = get_logger(__name__)


class RunParseUseCase:
    def __init__(self, engine: ScraperEngine, settings: Settings) -> None:
        self._engine = engine
        self._settings = settings

    async def execute(self, request: ParseRequest) -> ParseResult:
        if len(request.rules) > self._settings.max_extraction_rules:
            return ParseResult(
                success=False,
                error=ErrorInfo(
                    kind=ErrorKind.INVALID_REQUEST,
                    message=f"Too many extraction rules (max {self._settings.max_extraction_rules}).",
                ),
            )

        start = time.perf_counter()
        try:
            rules = self._engine.parse_html(request.html, request.base_url, request.rules)
        except PlaygroundError as exc:
            return ParseResult(
                success=False,
                error=ErrorInfo(kind=exc.kind, message=exc.message, detail=exc.detail),
            )
        elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
        return ParseResult(success=True, rules=rules, elapsed_ms=elapsed_ms)
