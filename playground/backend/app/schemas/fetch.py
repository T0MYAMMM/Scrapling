"""Pydantic v2 schemas for the fetch endpoint and shared result models."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.exceptions import ErrorKind
from app.domain.entities import ExtractionKind, FetcherType, HttpMethod


class BrowserOptions(BaseModel):
    """Options that apply to the ``dynamic`` and ``stealthy`` browser fetchers.

    Field names mirror Scrapling's fetcher keyword arguments 1:1 so the engine
    adapter can forward them with minimal translation.
    """

    model_config = ConfigDict(extra="forbid")

    headless: bool = True
    network_idle: bool = False
    disable_resources: bool = False
    block_ads: bool = False
    dns_over_https: bool = False
    google_search: bool = True
    load_dom: bool = True
    wait: int = Field(default=0, ge=0, description="ms to wait after load before returning")
    wait_selector: str | None = None
    wait_selector_state: str = "attached"
    # Stealthy-only knobs (ignored by the dynamic fetcher).
    solve_cloudflare: bool = False
    block_webrtc: bool = False
    hide_canvas: bool = False
    allow_webgl: bool = True


class ExtractionRule(BaseModel):
    """A single, named extraction rule applied to a fetched/pasted document."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=120)
    kind: ExtractionKind = ExtractionKind.CSS
    query: str = Field(..., min_length=1)
    # For css/xpath: pull this attribute instead of the element (e.g. "href").
    attribute: str | None = None
    first_only: bool = False
    # Smart Element Tracking (adaptive) options — Scrapling's flagship feature.
    adaptive: bool = False
    identifier: str | None = None
    auto_save: bool = False
    percentage: int = Field(default=40, ge=0, le=100)


class FetchRequest(BaseModel):
    """Everything needed to fully describe one fetch (the backend is stateless)."""

    model_config = ConfigDict(extra="forbid")

    url: str = Field(..., min_length=1, description="Target URL")
    fetcher: FetcherType = FetcherType.BASIC
    method: HttpMethod = HttpMethod.GET

    headers: dict[str, str] = Field(default_factory=dict)
    params: dict[str, str] = Field(default_factory=dict)
    cookies: dict[str, str] = Field(default_factory=dict)
    # Request body — only one of these is used (json takes priority).
    json_body: dict[str, Any] | None = None
    form_data: dict[str, str] | None = None

    proxy: str | None = Field(default=None, description="e.g. http://user:pass@host:port")
    timeout_ms: int = Field(default=30_000, ge=1_000)
    follow_redirects: bool = True
    # curl_cffi TLS/browser impersonation for the basic/async fetchers.
    impersonate: str | None = Field(default=None, examples=["chrome", "firefox"])
    stealthy_headers: bool = True

    browser: BrowserOptions = Field(default_factory=BrowserOptions)
    rules: list[ExtractionRule] = Field(default_factory=list)

    @field_validator("url")
    @classmethod
    def _validate_url(cls, v: str) -> str:
        v = v.strip()
        if not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("URL must start with http:// or https://")
        return v


class ErrorInfo(BaseModel):
    """UI-facing error envelope (PRD N4)."""

    kind: ErrorKind = ErrorKind.UNKNOWN
    message: str
    detail: str | None = None


class PerformanceMetrics(BaseModel):
    """Performance + anti-bot metadata attached to every fetch result."""

    elapsed_ms: float = Field(..., description="Wall-clock duration of the fetch")
    payload_bytes: int = 0
    payload_human: str = "0 B"
    fetcher: FetcherType
    anti_bot_status: str = "n/a"  # "pass" | "challenge_solved" | "blocked" | "n/a"
    used_proxy: bool = False


class RuleResult(BaseModel):
    """Output of applying one ExtractionRule."""

    name: str
    kind: ExtractionKind
    query: str
    match_count: int = 0
    values: list[str] = Field(default_factory=list)
    elapsed_ms: float = 0.0
    error: str | None = None


class FetchResult(BaseModel):
    """Unified fetch response surfaced to the UI."""

    success: bool
    error: ErrorInfo | None = None

    # Present when success is True.
    status: int | None = None
    reason: str | None = None
    url: str | None = None
    final_url: str | None = None
    method: str | None = None
    encoding: str | None = None

    headers: dict[str, str] = Field(default_factory=dict)
    request_headers: dict[str, str] = Field(default_factory=dict)
    cookies: dict[str, str] = Field(default_factory=dict)
    history: list[str] = Field(default_factory=list)

    html: str | None = None
    html_truncated: bool = False

    metrics: PerformanceMetrics | None = None
    rules: list[RuleResult] = Field(default_factory=list)
