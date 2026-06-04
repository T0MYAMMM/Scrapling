"""Apply extraction rules to a Scrapling ``Selector``.

Kept separate from the engine so the parsing logic is unit-testable in isolation
and reused by both ``/fetch`` (inline rules) and ``/parse`` (pasted HTML).
"""

from __future__ import annotations

import time
from typing import Any

from app.core.logging import get_logger
from app.domain.entities import ExtractionKind
from app.schemas.fetch import ExtractionRule, RuleResult

logger = get_logger(__name__)


def _value_of(item: Any, attribute: str | None) -> str:
    """Best-effort conversion of a single matched node to a string value."""
    # Pseudo-element results (``::text`` / ``::attr()``) come back as strings.
    if isinstance(item, str):
        return item
    try:
        if attribute:
            attr = item.attrib.get(attribute)
            return "" if attr is None else str(attr)
        # No attribute requested → the visible text of the element.
        text = item.get_all_text(strip=True)
        return str(text)
    except Exception:  # pragma: no cover - defensive against odd node types
        return str(item)


def _run_css_xpath(selector: Any, rule: ExtractionRule) -> list[str]:
    finder = selector.css if rule.kind is ExtractionKind.CSS else selector.xpath
    matches = finder(
        rule.query,
        identifier=rule.identifier or "",
        adaptive=rule.adaptive,
        auto_save=rule.auto_save,
        percentage=rule.percentage,
    )
    items = list(matches)
    if rule.first_only:
        items = items[:1]
    return [_value_of(it, rule.attribute) for it in items]


def _run_text(selector: Any, rule: ExtractionRule) -> list[str]:
    """``text`` kind: CSS-select nodes, always return their text content."""
    matches = list(selector.css(rule.query))
    if rule.first_only:
        matches = matches[:1]
    return [_value_of(it, None) for it in matches]


def _run_regex(selector: Any, rule: ExtractionRule) -> list[str]:
    # ``Selector.re`` only sees an element's *own* text, so regex over a whole
    # document must run against the flattened text of all descendants.
    text = selector.get_all_text()
    if rule.first_only:
        match = text.re_first(rule.query)
        return [str(match)] if match else []
    return [str(m) for m in text.re(rule.query)]


def _run_find_all(selector: Any, rule: ExtractionRule) -> list[str]:
    """``find_all`` kind: ``query`` is a tag; ``attribute`` may carry ``key=value``."""
    attrs: dict[str, str] = {}
    if rule.attribute and "=" in rule.attribute:
        key, _, val = rule.attribute.partition("=")
        attrs[key.strip()] = val.strip()
    matches = list(selector.find_all(rule.query, **attrs))
    if rule.first_only:
        matches = matches[:1]
    return [_value_of(it, None) for it in matches]


_DISPATCH = {
    ExtractionKind.CSS: _run_css_xpath,
    ExtractionKind.XPATH: _run_css_xpath,
    ExtractionKind.TEXT: _run_text,
    ExtractionKind.REGEX: _run_regex,
    ExtractionKind.FIND_ALL: _run_find_all,
}


def apply_rule(selector: Any, rule: ExtractionRule) -> RuleResult:
    """Apply a single rule, capturing timing and any per-rule error gracefully."""
    start = time.perf_counter()
    result = RuleResult(name=rule.name, kind=rule.kind, query=rule.query)
    try:
        values = _DISPATCH[rule.kind](selector, rule)
        result.values = values
        result.match_count = len(values)
    except Exception as exc:
        # A bad selector for one rule must not fail the whole request.
        logger.info("Rule %r failed: %s", rule.name, exc)
        result.error = f"{type(exc).__name__}: {exc}"
    result.elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
    return result


def apply_rules(selector: Any, rules: list[ExtractionRule]) -> list[RuleResult]:
    """Apply every rule in order."""
    return [apply_rule(selector, rule) for rule in rules]
