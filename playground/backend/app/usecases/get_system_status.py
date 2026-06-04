"""Usecase: assemble the dashboard system status and the fetcher catalog."""

from __future__ import annotations

from app.core.logging import get_logger
from app.domain.entities import FetcherType, HttpMethod
from app.infrastructure.system_monitor import get_resource_usage
from app.interfaces.scraper import ScraperEngine
from app.schemas.system import FetcherCatalog, FetcherInfo, SystemStatus

logger = get_logger(__name__)

_FETCHER_META: dict[FetcherType, dict[str, str]] = {
    FetcherType.BASIC: {
        "label": "Basic",
        "engine": "curl_cffi (sync)",
        "description": "Fast HTTP requests with TLS impersonation. GET/POST/PUT/DELETE.",
    },
    FetcherType.ASYNC: {
        "label": "Async",
        "engine": "curl_cffi (async)",
        "description": "Non-blocking HTTP requests with TLS impersonation.",
    },
    FetcherType.DYNAMIC: {
        "label": "Dynamic",
        "engine": "Chromium / Playwright",
        "description": "Full browser automation for JS-rendered pages.",
    },
    FetcherType.STEALTHY: {
        "label": "Stealthy",
        "engine": "modified-Chromium",
        "description": "Undetectable browser with anti-bot / Cloudflare bypass.",
    },
}


class GetSystemStatusUseCase:
    def __init__(self, engine: ScraperEngine) -> None:
        self._engine = engine

    def status(self) -> SystemStatus:
        availability = self._engine.fetcher_availability()
        notes: list[str] = []
        if not any(availability.values()):
            notes.append("No fetchers available — check that scrapling[fetchers] is installed.")
        if not availability.get(FetcherType.DYNAMIC, False):
            notes.append("Browser fetchers need Playwright + Chromium (run: scrapling install).")

        return SystemStatus(
            worker_online=True,
            scrapling_version=self._engine.scrapling_version,
            scrapling_installed=self._engine.scrapling_version is not None,
            fetchers_available=availability,
            resources=get_resource_usage(),
            notes=notes,
        )

    def catalog(self) -> FetcherCatalog:
        availability = self._engine.fetcher_availability()
        infos: list[FetcherInfo] = []
        for ftype, meta in _FETCHER_META.items():
            methods = (
                [HttpMethod.GET]
                if ftype.is_browser
                else [HttpMethod.GET, HttpMethod.POST, HttpMethod.PUT, HttpMethod.DELETE]
            )
            infos.append(
                FetcherInfo(
                    type=ftype,
                    label=meta["label"],
                    engine=meta["engine"],
                    description=meta["description"],
                    is_browser=ftype.is_browser,
                    available=availability.get(ftype, False),
                    methods=methods,
                )
            )
        return FetcherCatalog(fetchers=infos)
