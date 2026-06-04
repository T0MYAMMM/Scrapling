"""Parser Playground state: paste HTML → apply rules → /parse."""

from __future__ import annotations

from typing import Any

import reflex as rx

from scrapling_playground import api

SAMPLE_HTML = """<html><body>
  <h1 class="title">Scrapling Playground</h1>
  <ul class="products">
    <li class="product" data-id="1"><span class="name">Widget</span><span class="price">$19.99</span></li>
    <li class="product" data-id="2"><span class="name">Gadget</span><span class="price">$24.50</span></li>
  </ul>
  <a href="/page/1">next</a>
</body></html>"""


class ParserState(rx.State):
    html: str = SAMPLE_HTML
    base_url: str = "https://example.com"

    # Each rule: {name, kind, query, attribute, first_only, adaptive, percentage}
    rule_rows: list[dict[str, Any]] = [
        {"name": "names", "kind": "css", "query": ".name::text", "attribute": "", "first_only": False},
        {"name": "prices", "kind": "css", "query": ".price::text", "attribute": "", "first_only": False},
    ]

    is_loading: bool = False
    has_result: bool = False
    error_kind: str = ""
    error_message: str = ""
    error_detail: str = ""
    elapsed_ms: float = 0.0
    results: list[dict] = []

    def set_field(self, field: str, value: Any):
        current = getattr(self, field)
        if isinstance(current, bool):
            value = bool(value)
        elif isinstance(current, int):
            try:
                value = int(value)
            except (TypeError, ValueError):
                value = current
        setattr(self, field, value)

    def add_rule(self):
        self.rule_rows.append(
            {"name": "", "kind": "css", "query": "", "attribute": "", "first_only": False}
        )

    def remove_rule(self, index: int):
        del self.rule_rows[index]

    def set_rule_field(self, index: int, field: str, value: Any):
        self.rule_rows[index][field] = value

    def toggle_rule_first(self, index: int, value: bool):
        self.rule_rows[index]["first_only"] = value

    def load_sample(self):
        self.html = SAMPLE_HTML

    @rx.event(background=True)
    async def submit(self):
        async with self:
            self.is_loading = True
            self.has_result = False
            self.error_kind = ""
            self.error_message = ""
            payload = {
                "html": self.html,
                "base_url": self.base_url.strip() or "https://example.com",
                "rules": [
                    {
                        "name": r["name"] or f"rule_{i + 1}",
                        "kind": r["kind"],
                        "query": r["query"],
                        "attribute": (r.get("attribute") or None),
                        "first_only": bool(r.get("first_only")),
                    }
                    for i, r in enumerate(self.rule_rows)
                    if r.get("query")
                ],
            }
        try:
            data = await api.post_parse(payload)
        except api.BackendError as exc:
            async with self:
                self.is_loading = False
                self.error_kind = "connection_error"
                self.error_message = str(exc)
            return

        async with self:
            self.is_loading = False
            if not data.get("success", False):
                err = data.get("error") or {}
                self.error_kind = err.get("kind", "unknown")
                self.error_message = err.get("message", "Unknown error.")
                self.error_detail = err.get("detail") or ""
                return
            self.results = list(data.get("rules") or [])
            self.elapsed_ms = float(data.get("elapsed_ms", 0.0))
            self.has_result = True
