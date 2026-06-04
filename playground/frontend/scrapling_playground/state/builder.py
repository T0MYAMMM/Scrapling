"""Request Builder state: complex form input → /fetch → result + history."""

from __future__ import annotations

import json
from typing import Any

import reflex as rx

from scrapling_playground import api

FETCHER_OPTIONS = ["basic", "async", "dynamic", "stealthy"]
METHOD_OPTIONS = ["GET", "POST", "PUT", "DELETE"]
RULE_KINDS = ["css", "xpath", "text", "regex", "find_all"]
BODY_TYPES = ["none", "json", "form"]
WAIT_STATES = ["attached", "visible", "hidden", "detached"]


def _kv(rows: list[dict], a: str = "key", b: str = "value") -> dict[str, str]:
    """Turn editable rows into a dict, dropping blank keys."""
    return {r[a]: r[b] for r in rows if r.get(a)}


class BuilderState(rx.State):
    """Drives the Request Builder page."""

    # --- request inputs --------------------------------------------------
    fetcher: str = "basic"
    method: str = "GET"
    url: str = "https://example.com"

    header_rows: list[dict[str, str]] = []
    param_rows: list[dict[str, str]] = []
    cookie_rows: list[dict[str, str]] = []

    body_type: str = "none"
    body_text: str = ""

    proxy: str = ""
    impersonate: str = ""
    timeout_ms: int = 30000
    follow_redirects: bool = True

    # --- browser options -------------------------------------------------
    headless: bool = True
    network_idle: bool = False
    disable_resources: bool = False
    block_ads: bool = False
    dns_over_https: bool = False
    google_search: bool = True
    load_dom: bool = True
    wait: int = 0
    wait_selector: str = ""
    wait_selector_state: str = "attached"
    solve_cloudflare: bool = False
    block_webrtc: bool = False
    hide_canvas: bool = False
    allow_webgl: bool = True

    # --- inline extraction rules ----------------------------------------
    # Each rule: {name, kind, query, attribute, first_only}
    rule_rows: list[dict[str, Any]] = []

    # --- result / status -------------------------------------------------
    is_loading: bool = False
    has_result: bool = False
    active_tab: str = "parsed"

    error_kind: str = ""
    error_message: str = ""
    error_detail: str = ""

    res_status: int = 0
    res_reason: str = ""
    res_final_url: str = ""
    res_method: str = ""
    res_elapsed_ms: float = 0.0
    res_payload_human: str = ""
    res_anti_bot: str = ""
    res_html: str = ""
    res_html_truncated: bool = False
    res_headers: list[dict[str, str]] = []
    res_cookies: list[dict[str, str]] = []
    res_history: list[str] = []
    res_rules: list[dict] = []

    recent_tasks: list[dict] = []

    # ------------------------------------------------------------------ #
    # Computed helpers
    # ------------------------------------------------------------------ #
    @rx.var
    def is_browser_fetcher(self) -> bool:
        return self.fetcher in ("dynamic", "stealthy")

    @rx.var
    def is_stealthy(self) -> bool:
        return self.fetcher == "stealthy"

    @rx.var
    def supports_body(self) -> bool:
        return self.method in ("POST", "PUT", "DELETE") and not self.is_browser_fetcher

    @rx.var
    def status_color(self) -> str:
        s = self.res_status
        if s == 0:
            return "gray"
        if s < 300:
            return "green"
        if s < 400:
            return "amber"
        return "red"

    @rx.var
    def anti_bot_color(self) -> str:
        return {"pass": "green", "challenge_solved": "green", "blocked": "red"}.get(
            self.res_anti_bot, "gray"
        )

    # ------------------------------------------------------------------ #
    # Generic, type-coercing field setter (Reflex 0.9 dropped auto-setters)
    # ------------------------------------------------------------------ #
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

    # ------------------------------------------------------------------ #
    # Row editors (headers / params / cookies)
    # ------------------------------------------------------------------ #
    def add_header(self):
        self.header_rows.append({"key": "", "value": ""})

    def remove_header(self, index: int):
        del self.header_rows[index]

    def set_header_key(self, index: int, value: str):
        self.header_rows[index]["key"] = value

    def set_header_value(self, index: int, value: str):
        self.header_rows[index]["value"] = value

    def add_param(self):
        self.param_rows.append({"key": "", "value": ""})

    def remove_param(self, index: int):
        del self.param_rows[index]

    def set_param_key(self, index: int, value: str):
        self.param_rows[index]["key"] = value

    def set_param_value(self, index: int, value: str):
        self.param_rows[index]["value"] = value

    def add_cookie(self):
        self.cookie_rows.append({"key": "", "value": ""})

    def remove_cookie(self, index: int):
        del self.cookie_rows[index]

    def set_cookie_key(self, index: int, value: str):
        self.cookie_rows[index]["key"] = value

    def set_cookie_value(self, index: int, value: str):
        self.cookie_rows[index]["value"] = value

    # ------------------------------------------------------------------ #
    # Rule editor
    # ------------------------------------------------------------------ #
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

    # ------------------------------------------------------------------ #
    # Submit
    # ------------------------------------------------------------------ #
    def _build_payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "url": self.url.strip(),
            "fetcher": self.fetcher,
            "method": self.method,
            "headers": _kv(self.header_rows),
            "params": _kv(self.param_rows),
            "cookies": _kv(self.cookie_rows),
            "timeout_ms": int(self.timeout_ms),
            "follow_redirects": self.follow_redirects,
            "stealthy_headers": True,
            "browser": {
                "headless": self.headless,
                "network_idle": self.network_idle,
                "disable_resources": self.disable_resources,
                "block_ads": self.block_ads,
                "dns_over_https": self.dns_over_https,
                "google_search": self.google_search,
                "load_dom": self.load_dom,
                "wait": int(self.wait),
                "wait_selector": self.wait_selector or None,
                "wait_selector_state": self.wait_selector_state,
                "solve_cloudflare": self.solve_cloudflare,
                "block_webrtc": self.block_webrtc,
                "hide_canvas": self.hide_canvas,
                "allow_webgl": self.allow_webgl,
            },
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
        if self.proxy.strip():
            payload["proxy"] = self.proxy.strip()
        if self.impersonate.strip():
            payload["impersonate"] = self.impersonate.strip()
        if self.supports_body and self.body_type != "none" and self.body_text.strip():
            if self.body_type == "json":
                payload["json_body"] = json.loads(self.body_text)
            else:
                payload["form_data"] = _kv(
                    [
                        {"key": k.strip(), "value": v.strip()}
                        for line in self.body_text.splitlines()
                        if "=" in line
                        for k, _, v in [line.partition("=")]
                    ]
                )
        return payload

    @rx.event(background=True)
    async def submit(self):
        async with self:
            self.is_loading = True
            self.has_result = False
            self.error_kind = ""
            self.error_message = ""
            self.error_detail = ""

        # Build payload (validation errors handled gracefully).
        try:
            async with self:
                payload = self._build_payload()
        except json.JSONDecodeError as exc:
            async with self:
                self.is_loading = False
                self.error_kind = "invalid_request"
                self.error_message = "Request body is not valid JSON."
                self.error_detail = str(exc)
            return

        try:
            data = await api.post_fetch(payload)
        except api.BackendError as exc:
            async with self:
                self.is_loading = False
                self.error_kind = "connection_error"
                self.error_message = str(exc)
            return

        async with self:
            self.is_loading = False
            self._apply_result(data)

    def _apply_result(self, data: dict[str, Any]):
        if not data.get("success", False):
            err = data.get("error") or {}
            self.error_kind = err.get("kind", "unknown")
            self.error_message = err.get("message", "Unknown error.")
            self.error_detail = err.get("detail") or ""
            self.has_result = False
            return

        metrics = data.get("metrics") or {}
        self.res_status = int(data.get("status") or 0)
        self.res_reason = data.get("reason") or ""
        self.res_final_url = data.get("final_url") or ""
        self.res_method = data.get("method") or ""
        self.res_elapsed_ms = float(metrics.get("elapsed_ms", 0.0))
        self.res_payload_human = metrics.get("payload_human", "")
        self.res_anti_bot = metrics.get("anti_bot_status", "n/a")
        self.res_html = data.get("html") or ""
        self.res_html_truncated = bool(data.get("html_truncated"))
        self.res_headers = [{"key": k, "value": v} for k, v in (data.get("headers") or {}).items()]
        self.res_cookies = [{"key": k, "value": v} for k, v in (data.get("cookies") or {}).items()]
        self.res_history = list(data.get("history") or [])
        self.res_rules = list(data.get("rules") or [])
        self.has_result = True
        self.active_tab = "parsed" if self.res_rules else "html"

        # Prepend a compact summary to the client-side history.
        self.recent_tasks.insert(
            0,
            {
                "status": self.res_status,
                "method": self.res_method,
                "url": self.res_final_url,
                "fetcher": self.fetcher,
                "elapsed": f"{self.res_elapsed_ms:.0f}ms",
                "size": self.res_payload_human,
            },
        )
        self.recent_tasks = self.recent_tasks[:15]
