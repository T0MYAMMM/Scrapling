"""Validation tests for the Pydantic v2 contract — no external deps required."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.domain.entities import FetcherType, HttpMethod
from app.schemas.fetch import BrowserOptions, FetchRequest


def test_fetch_request_defaults():
    req = FetchRequest(url="https://example.com")
    assert req.fetcher is FetcherType.BASIC
    assert req.method is HttpMethod.GET
    assert req.timeout_ms == 30_000
    assert isinstance(req.browser, BrowserOptions)


def test_url_must_be_http():
    with pytest.raises(ValidationError):
        FetchRequest(url="ftp://example.com")


def test_url_is_stripped():
    req = FetchRequest(url="  https://example.com  ")
    assert req.url == "https://example.com"


def test_extra_fields_forbidden():
    with pytest.raises(ValidationError):
        FetchRequest(url="https://example.com", bogus=True)  # type: ignore[call-arg]


def test_browser_is_browser_flag():
    assert FetcherType.DYNAMIC.is_browser
    assert FetcherType.STEALTHY.is_browser
    assert not FetcherType.BASIC.is_browser
