"""Dashboard state: polls the backend for worker/system status and the catalog."""

from __future__ import annotations

import reflex as rx

from scrapling_playground import api


class DashboardState(rx.State):
    """Holds the system status + fetcher catalog shown on the dashboard."""

    loading: bool = False
    reachable: bool = True
    error: str = ""

    scrapling_version: str = "—"
    scrapling_installed: bool = False
    worker_online: bool = False

    cpu_percent: float = 0.0
    cpu_cores: int = 0
    memory_percent: float = 0.0
    memory_used_mb: float = 0.0
    memory_total_mb: float = 0.0

    notes: list[str] = []
    # Each item: {"type","label","engine","description","available","is_browser"}
    fetchers: list[dict] = []

    @rx.event(background=True)
    async def load(self):
        """Fetch status + catalog from the backend (safe to call repeatedly)."""
        async with self:
            self.loading = True
            self.error = ""
        try:
            status = await api.get_system_status()
            catalog = await api.get_fetchers()
        except api.BackendError as exc:
            async with self:
                self.reachable = False
                self.error = str(exc)
                self.loading = False
            return

        async with self:
            self.reachable = True
            res = status.get("resources", {})
            self.scrapling_version = status.get("scrapling_version") or "not installed"
            self.scrapling_installed = bool(status.get("scrapling_installed"))
            self.worker_online = bool(status.get("worker_online"))
            self.cpu_percent = float(res.get("cpu_percent", 0.0))
            self.cpu_cores = int(res.get("cpu_cores", 0))
            self.memory_percent = float(res.get("memory_percent", 0.0))
            self.memory_used_mb = float(res.get("memory_used_mb", 0.0))
            self.memory_total_mb = float(res.get("memory_total_mb", 0.0))
            self.notes = list(status.get("notes", []))
            self.fetchers = list(catalog.get("fetchers", []))
            self.loading = False

    @rx.var
    def memory_summary(self) -> str:
        return f"{self.memory_used_mb / 1024:.1f} / {self.memory_total_mb / 1024:.1f} GB"
