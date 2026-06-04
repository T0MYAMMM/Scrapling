"""Host resource metrics for the dashboard, backed by ``psutil`` when available."""

from __future__ import annotations

from app.core.logging import get_logger
from app.schemas.system import ResourceUsage

logger = get_logger(__name__)

try:  # psutil is optional — degrade gracefully if it is not installed.
    import psutil

    _PSUTIL = True
except Exception:  # pragma: no cover - environment dependent
    _PSUTIL = False
    logger.warning("psutil not available; resource metrics will be empty.")


def get_resource_usage() -> ResourceUsage:
    """Return current CPU/memory usage, or zeros if psutil is unavailable."""
    if not _PSUTIL:
        return ResourceUsage()

    try:
        vm = psutil.virtual_memory()
        return ResourceUsage(
            cpu_percent=psutil.cpu_percent(interval=0.0),
            cpu_cores=psutil.cpu_count(logical=True) or 0,
            memory_percent=vm.percent,
            memory_used_mb=round((vm.total - vm.available) / 1_048_576, 1),
            memory_total_mb=round(vm.total / 1_048_576, 1),
        )
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Failed to read resource usage: %s", exc)
        return ResourceUsage()
