"""Pure domain enums shared across layers.

These are intentionally dependency-free (no Pydantic, no Scrapling) so the inner
layers stay clean and trivially testable.
"""

from __future__ import annotations

from enum import Enum


class FetcherType(str, Enum):
    """The four Scrapling fetcher families exposed by the playground."""

    BASIC = "basic"        # scrapling.Fetcher          (sync, curl_cffi)
    ASYNC = "async"        # scrapling.AsyncFetcher     (async, curl_cffi)
    DYNAMIC = "dynamic"    # scrapling.DynamicFetcher   (Chromium / Playwright)
    STEALTHY = "stealthy"  # scrapling.StealthyFetcher  (modified-Chromium)

    @property
    def is_browser(self) -> bool:
        """Whether this fetcher drives a real browser (heavier, needs Playwright)."""
        return self in (FetcherType.DYNAMIC, FetcherType.STEALTHY)


class HttpMethod(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"


class ExtractionKind(str, Enum):
    """Supported extraction-rule strategies, mapped onto the Scrapling parser."""

    CSS = "css"
    XPATH = "xpath"
    TEXT = "text"          # .get_all_text() of matched nodes
    REGEX = "regex"        # .re() / .re_first() over the document text
    FIND_ALL = "find_all"  # .find_all(tag, **attributes)
