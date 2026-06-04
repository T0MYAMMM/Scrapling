"""The ``ScraperEngine`` port and the framework-agnostic value objects it returns.

Usecases depend on this abstraction, never on Scrapling directly. The concrete
adapter lives in ``app.infrastructure.scrapling_engine``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from app.domain.entities import FetcherType
from app.schemas.fetch import ExtractionRule, FetchRequest, RuleResult


@dataclass(slots=True)
class RawResponse:
    """A normalized, framework-agnostic view of a Scrapling ``Response``.

    The adapter fills this in; usecases map it onto the public Pydantic schemas.
    The opaque ``selector`` handle is carried so the parsing service can apply
    extraction rules without re-parsing the HTML.
    """

    status: int
    reason: str
    url: str
    final_url: str
    method: str
    encoding: str
    headers: dict[str, str] = field(default_factory=dict)
    request_headers: dict[str, str] = field(default_factory=dict)
    cookies: dict[str, str] = field(default_factory=dict)
    history: list[str] = field(default_factory=list)
    html: str = ""
    payload_bytes: int = 0
    anti_bot_status: str = "n/a"
    used_proxy: bool = False
    selector: Any = None  # underlying scrapling Selector/Response handle


@runtime_checkable
class ScraperEngine(Protocol):
    """Port: anything that can fetch a URL and parse HTML for the playground."""

    def fetcher_availability(self) -> dict[FetcherType, bool]:
        """Return which fetcher families are usable in the current environment."""
        ...

    @property
    def scrapling_version(self) -> str | None:
        """Installed Scrapling version, or ``None`` if not importable."""

    async def fetch(self, request: FetchRequest) -> RawResponse:
        """Execute a fetch, offloading blocking work off the event loop."""

    def parse_html(
        self, html: str, base_url: str, rules: list[ExtractionRule]
    ) -> list[RuleResult]:
        """Parse a raw HTML string and apply extraction rules."""

    def apply_rules(
        self, selector: Any, rules: list[ExtractionRule]
    ) -> list[RuleResult]:
        """Apply extraction rules to an already-parsed selector handle."""
