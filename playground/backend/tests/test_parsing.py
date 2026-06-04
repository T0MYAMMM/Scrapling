"""Unit tests for the extraction-rule engine against a real Scrapling Selector.

These tests need only the parser (lxml) — no network or browser — so they run
anywhere ``scrapling`` is importable.
"""

from __future__ import annotations

import pytest

from app.domain.entities import ExtractionKind
from app.infrastructure import parsing
from app.schemas.fetch import ExtractionRule

Selector = pytest.importorskip("scrapling.parser").Selector

HTML = """
<html><body>
  <h1 id="title">Hello World</h1>
  <ul class="items">
    <li class="item">alpha</li>
    <li class="item">beta</li>
  </ul>
  <a href="/one">one</a>
  <a href="/two">two</a>
  <span class="price">$19.99</span>
  <span class="price">$5.00</span>
</body></html>
"""


@pytest.fixture
def selector():
    return Selector(content=HTML, url="https://example.com")


def _rule(**kw) -> ExtractionRule:
    kw.setdefault("name", "r")
    return ExtractionRule(**kw)


def test_css_text(selector):
    res = parsing.apply_rule(selector, _rule(kind=ExtractionKind.CSS, query="h1::text"))
    assert res.values == ["Hello World"]
    assert res.match_count == 1
    assert res.error is None


def test_css_attribute(selector):
    res = parsing.apply_rule(selector, _rule(kind=ExtractionKind.CSS, query="a", attribute="href"))
    assert res.values == ["/one", "/two"]


def test_css_first_only(selector):
    res = parsing.apply_rule(
        selector, _rule(kind=ExtractionKind.CSS, query="li.item", first_only=True)
    )
    assert res.values == ["alpha"]


def test_xpath_text(selector):
    res = parsing.apply_rule(selector, _rule(kind=ExtractionKind.XPATH, query="//li"))
    assert res.values == ["alpha", "beta"]


def test_regex_all(selector):
    res = parsing.apply_rule(selector, _rule(kind=ExtractionKind.REGEX, query=r"\$[0-9.]+"))
    assert res.values == ["$19.99", "$5.00"]


def test_regex_first(selector):
    res = parsing.apply_rule(
        selector, _rule(kind=ExtractionKind.REGEX, query=r"\$[0-9.]+", first_only=True)
    )
    assert res.values == ["$19.99"]


def test_find_all_with_attribute(selector):
    res = parsing.apply_rule(
        selector, _rule(kind=ExtractionKind.FIND_ALL, query="li", attribute="class=item")
    )
    assert res.values == ["alpha", "beta"]


def test_invalid_selector_is_graceful(selector):
    res = parsing.apply_rule(selector, _rule(kind=ExtractionKind.CSS, query="<<<bad>>>"))
    # A bad selector must not raise — it reports an error on the rule result.
    assert res.error is not None
    assert res.values == []
