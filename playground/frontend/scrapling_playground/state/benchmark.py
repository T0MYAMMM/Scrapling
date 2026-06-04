"""Benchmark state: run the same URL across fetchers and compare latency."""

from __future__ import annotations

import reflex as rx

from scrapling_playground import api


class BenchmarkState(rx.State):
    url: str = "https://example.com"
    runs: int = 5
    timeout_ms: int = 30000
    proxy: str = ""

    use_basic: bool = True
    use_async: bool = True
    use_dynamic: bool = False
    use_stealthy: bool = False

    is_loading: bool = False
    has_result: bool = False
    error_kind: str = ""
    error_message: str = ""
    total_elapsed_ms: float = 0.0
    rows: list[dict] = []

    def set_field(self, field: str, value):
        current = getattr(self, field)
        if isinstance(current, bool):
            value = bool(value)
        elif isinstance(current, int):
            try:
                value = int(value)
            except (TypeError, ValueError):
                value = current
        setattr(self, field, value)

    @rx.var
    def selected_fetchers(self) -> list[str]:
        chosen: list[str] = []
        if self.use_basic:
            chosen.append("basic")
        if self.use_async:
            chosen.append("async")
        if self.use_dynamic:
            chosen.append("dynamic")
        if self.use_stealthy:
            chosen.append("stealthy")
        return chosen

    @rx.event(background=True)
    async def submit(self):
        async with self:
            fetchers = self.selected_fetchers
            if not fetchers:
                self.error_kind = "invalid_request"
                self.error_message = "Select at least one fetcher to benchmark."
                self.has_result = False
                return
            self.is_loading = True
            self.has_result = False
            self.error_kind = ""
            self.error_message = ""
            payload = {
                "url": self.url.strip(),
                "fetchers": fetchers,
                "runs": int(self.runs),
                "timeout_ms": int(self.timeout_ms),
                "proxy": self.proxy.strip() or None,
            }
        try:
            data = await api.post_benchmark(payload)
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
                return
            self.total_elapsed_ms = float(data.get("total_elapsed_ms", 0.0))
            rows = []
            for r in data.get("results", []):
                lat = r.get("latency", {})
                rows.append(
                    {
                        "fetcher": r.get("fetcher", ""),
                        "runs": r.get("runs", 0),
                        "ok": f"{r.get('successes', 0)}/{r.get('runs', 0)}",
                        "success_rate": f"{r.get('success_rate', 0)}%",
                        "mean": f"{lat.get('mean_ms', 0)}ms",
                        "median": f"{lat.get('median_ms', 0)}ms",
                        "p95": f"{lat.get('p95_ms', 0)}ms",
                        "min": f"{lat.get('min_ms', 0)}ms",
                        "max": f"{lat.get('max_ms', 0)}ms",
                        "size": r.get("avg_payload_human", "—"),
                        "error": (r.get("error") or {}).get("message", "") if r.get("error") else "",
                    }
                )
            self.rows = rows
            self.has_result = True
