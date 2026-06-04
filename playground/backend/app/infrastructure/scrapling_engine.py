"""The concrete ``ScraperEngine`` adapter wrapping the Scrapling library.

This is the *only* module that imports Scrapling. It:

* lazily imports the fetchers and reports their availability,
* translates a validated ``FetchRequest`` into the right Scrapling call,
* offloads the synchronous fetchers to a worker thread so the FastAPI event
  loop is never blocked (PRD N1),
* maps Scrapling/transport exceptions onto the typed ``PlaygroundError``
  hierarchy so the UI gets a clean, categorised error (PRD N4).
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode, urlparse

import anyio

from app.core.config import Settings
from app.core.exceptions import (
    AntiBotBlockError,
    ConnectionError_,
    EngineUnavailableError,
    InvalidRequestError,
    PlaygroundError,
    ProxyError,
    TimeoutError_,
)
from app.core.logging import get_logger
from app.domain.entities import FetcherType, HttpMethod
from app.infrastructure import parsing
from app.interfaces.scraper import RawResponse
from app.schemas.fetch import BrowserOptions, ExtractionRule, FetchRequest, RuleResult

logger = get_logger(__name__)


def human_bytes(num: int) -> str:
    """Format a byte count as a human-readable string."""
    value = float(num)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} GB"


class ScraplingEngine:
    """Concrete implementation of the ``ScraperEngine`` port."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._version: str | None = None
        self._scrapling_ok = False
        self._availability: dict[FetcherType, bool] = {}
        self._probe()

    # ------------------------------------------------------------------ #
    # Capability probing
    # ------------------------------------------------------------------ #
    def _probe(self) -> None:
        """Detect Scrapling + optional dependencies once at startup."""
        try:
            import scrapling

            self._version = getattr(scrapling, "__version__", None)
            self._scrapling_ok = True
        except Exception as exc:  # pragma: no cover - depends on env
            logger.warning("Scrapling is not importable: %s", exc)
            self._scrapling_ok = False

        curl_ok = self._module_importable("curl_cffi")
        browser_ok = self._module_importable("playwright")

        self._availability = {
            FetcherType.BASIC: self._scrapling_ok and curl_ok,
            FetcherType.ASYNC: self._scrapling_ok and curl_ok,
            FetcherType.DYNAMIC: self._scrapling_ok and browser_ok,
            FetcherType.STEALTHY: self._scrapling_ok and browser_ok,
        }
        logger.info(
            "Engine probe: scrapling=%s version=%s availability=%s",
            self._scrapling_ok,
            self._version,
            {k.value: v for k, v in self._availability.items()},
        )

    @staticmethod
    def _module_importable(name: str) -> bool:
        import importlib.util

        try:
            return importlib.util.find_spec(name) is not None
        except Exception:  # pragma: no cover - defensive
            return False

    # ------------------------------------------------------------------ #
    # Port: introspection
    # ------------------------------------------------------------------ #
    def fetcher_availability(self) -> dict[FetcherType, bool]:
        return dict(self._availability)

    @property
    def scrapling_version(self) -> str | None:
        return self._version

    # ------------------------------------------------------------------ #
    # Port: fetch
    # ------------------------------------------------------------------ #
    async def fetch(self, request: FetchRequest) -> RawResponse:
        if not self._availability.get(request.fetcher, False):
            raise EngineUnavailableError(
                f"The '{request.fetcher.value}' fetcher is not available in this "
                "environment.",
                detail="Install the optional dependencies (scrapling[fetchers]) "
                "and Playwright browsers for dynamic/stealthy fetching.",
            )

        try:
            if request.fetcher is FetcherType.ASYNC:
                response = await self._fetch_async(request)
            elif request.fetcher is FetcherType.BASIC:
                response = await anyio.to_thread.run_sync(self._fetch_basic, request)
            elif request.fetcher is FetcherType.DYNAMIC:
                response = await self._fetch_dynamic(request)
            else:  # STEALTHY
                response = await self._fetch_stealthy(request)
        except PlaygroundError:
            raise
        except Exception as exc:  # noqa: BLE001 - mapped to typed errors below
            raise self._map_exception(exc) from exc

        return self._to_raw(response, request)

    # ------------------------------------------------------------------ #
    # Static fetchers (curl_cffi)
    # ------------------------------------------------------------------ #
    def _static_kwargs(self, request: FetchRequest) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "timeout": request.timeout_ms / 1000.0,  # static API uses seconds
            "stealthy_headers": request.stealthy_headers,
            "follow_redirects": request.follow_redirects,
        }
        if request.headers:
            kwargs["headers"] = request.headers
        if request.params:
            kwargs["params"] = request.params
        if request.cookies:
            kwargs["cookies"] = request.cookies
        if request.proxy:
            kwargs["proxy"] = request.proxy
        if request.impersonate:
            kwargs["impersonate"] = request.impersonate
        if request.method in (HttpMethod.POST, HttpMethod.PUT, HttpMethod.DELETE):
            if request.json_body is not None:
                kwargs["json"] = request.json_body
            elif request.form_data is not None:
                kwargs["data"] = request.form_data
        return kwargs

    def _fetch_basic(self, request: FetchRequest) -> Any:
        from scrapling.fetchers import Fetcher

        method = getattr(Fetcher, request.method.value.lower())
        return method(request.url, **self._static_kwargs(request))

    async def _fetch_async(self, request: FetchRequest) -> Any:
        from scrapling.fetchers import AsyncFetcher

        method = getattr(AsyncFetcher, request.method.value.lower())
        return await method(request.url, **self._static_kwargs(request))

    # ------------------------------------------------------------------ #
    # Browser fetchers (Playwright / Chromium)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _browser_url(request: FetchRequest) -> str:
        """Browser fetchers take no ``params`` arg → fold them into the URL."""
        if not request.params:
            return request.url
        sep = "&" if urlparse(request.url).query else "?"
        return f"{request.url}{sep}{urlencode(request.params)}"

    @staticmethod
    def _browser_cookies(request: FetchRequest) -> list[dict[str, str]] | None:
        if not request.cookies:
            return None
        return [
            {"name": k, "value": v, "url": request.url}
            for k, v in request.cookies.items()
        ]

    def _common_browser_kwargs(self, request: FetchRequest, opts: BrowserOptions) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "headless": opts.headless,
            "network_idle": opts.network_idle,
            "disable_resources": opts.disable_resources,
            "block_ads": opts.block_ads,
            "dns_over_https": opts.dns_over_https,
            "google_search": opts.google_search,
            "load_dom": opts.load_dom,
            "wait": opts.wait,
            "timeout": request.timeout_ms,  # browser API uses milliseconds
        }
        if opts.wait_selector:
            kwargs["wait_selector"] = opts.wait_selector
            kwargs["wait_selector_state"] = opts.wait_selector_state
        if request.headers:
            kwargs["extra_headers"] = request.headers
        cookies = self._browser_cookies(request)
        if cookies:
            kwargs["cookies"] = cookies
        if request.proxy:
            kwargs["proxy"] = request.proxy
        return kwargs

    async def _fetch_dynamic(self, request: FetchRequest) -> Any:
        from scrapling.fetchers import DynamicFetcher

        kwargs = self._common_browser_kwargs(request, request.browser)
        return await DynamicFetcher.async_fetch(self._browser_url(request), **kwargs)

    async def _fetch_stealthy(self, request: FetchRequest) -> Any:
        from scrapling.fetchers import StealthyFetcher

        opts = request.browser
        kwargs = self._common_browser_kwargs(request, opts)
        kwargs.update(
            {
                "solve_cloudflare": opts.solve_cloudflare,
                "block_webrtc": opts.block_webrtc,
                "hide_canvas": opts.hide_canvas,
                "allow_webgl": opts.allow_webgl,
            }
        )
        return await StealthyFetcher.async_fetch(self._browser_url(request), **kwargs)

    # ------------------------------------------------------------------ #
    # Response normalization
    # ------------------------------------------------------------------ #
    def _to_raw(self, response: Any, request: FetchRequest) -> RawResponse:
        status = int(getattr(response, "status", 0) or 0)
        html = ""
        payload = 0
        try:
            html = str(response.html_content)
            payload = len(response.body) if response.body is not None else len(html.encode())
        except Exception:  # pragma: no cover - non-HTML / binary bodies
            html = ""

        history = []
        for h in getattr(response, "history", []) or []:
            history.append(str(getattr(h, "url", h)))

        return RawResponse(
            status=status,
            reason=str(getattr(response, "reason", "") or ""),
            url=request.url,
            final_url=str(getattr(response, "url", request.url)),
            method=request.method.value,
            encoding=str(getattr(response, "encoding", "utf-8") or "utf-8"),
            headers=self._as_str_dict(getattr(response, "headers", {})),
            request_headers=self._as_str_dict(getattr(response, "request_headers", {})),
            cookies=self._as_str_dict(getattr(response, "cookies", {})),
            history=history,
            html=html,
            payload_bytes=payload,
            anti_bot_status=self._infer_anti_bot(status, request),
            used_proxy=bool(request.proxy),
            selector=response,
        )

    @staticmethod
    def _as_str_dict(value: Any) -> dict[str, str]:
        if not value:
            return {}
        try:
            return {str(k): str(v) for k, v in dict(value).items()}
        except Exception:  # pragma: no cover - defensive
            return {}

    @staticmethod
    def _infer_anti_bot(status: int, request: FetchRequest) -> str:
        """Best-effort anti-bot status for the UI badge."""
        if request.fetcher is FetcherType.STEALTHY and request.browser.solve_cloudflare:
            return "challenge_solved" if status < 400 else "blocked"
        if status in (403, 429, 503):
            return "blocked"
        if not request.fetcher.is_browser:
            return "n/a"
        return "pass" if status < 400 else "blocked"

    # ------------------------------------------------------------------ #
    # Port: parsing
    # ------------------------------------------------------------------ #
    def parse_html(
        self, html: str, base_url: str, rules: list[ExtractionRule]
    ) -> list[RuleResult]:
        if not self._scrapling_ok:
            raise EngineUnavailableError("Scrapling is not installed in this environment.")
        from scrapling.parser import Selector

        try:
            selector = Selector(content=html, url=base_url)
        except Exception as exc:  # noqa: BLE001
            raise InvalidRequestError("Failed to parse the provided HTML.", detail=str(exc)) from exc
        return parsing.apply_rules(selector, rules)

    def apply_rules(self, selector: Any, rules: list[ExtractionRule]) -> list[RuleResult]:
        return parsing.apply_rules(selector, rules)

    # ------------------------------------------------------------------ #
    # Exception mapping (N4)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _map_exception(exc: Exception) -> PlaygroundError:
        name = type(exc).__name__.lower()
        text = str(exc).lower()

        if isinstance(exc, ImportError):
            return EngineUnavailableError(
                "A required dependency for this fetcher is missing.", detail=str(exc)
            )
        if "timeout" in name or "timeout" in text:
            return TimeoutError_("The request timed out.", detail=str(exc))
        if "proxy" in name or "proxy" in text:
            return ProxyError("The proxy connection failed.", detail=str(exc))
        if any(t in text for t in ("cloudflare", "captcha", "challenge", "blocked", "403", "verify you are human")):
            return AntiBotBlockError("The target site blocked the request (anti-bot).", detail=str(exc))
        if any(t in name for t in ("connection", "dns", "resolve", "ssl", "certificate")) or any(
            t in text for t in ("connection", "could not resolve", "name or service not known", "ssl")
        ):
            return ConnectionError_("Could not connect to the target.", detail=str(exc))
        logger.exception("Unmapped engine error")
        return PlaygroundError("The fetch failed unexpectedly.", detail=f"{type(exc).__name__}: {exc}")
