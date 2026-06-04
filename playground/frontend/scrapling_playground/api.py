"""Thin async HTTP client for talking to the FastAPI backend.

Runs server-side inside the Reflex backend, so it reaches the FastAPI service
over the Docker network via ``BACKEND_URL`` (default ``http://localhost:8000``
for local dev).
"""

from __future__ import annotations

import os
from typing import Any

import httpx

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000").rstrip("/")

# Generous default: browser fetchers + benchmarks can be slow.
_TIMEOUT = httpx.Timeout(180.0, connect=10.0)


class BackendError(Exception):
    """Raised when the backend is unreachable or returns a transport-level error."""


async def _request(method: str, path: str, *, json: dict[str, Any] | None = None) -> dict[str, Any]:
    url = f"{BACKEND_URL}/api{path}"
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            resp = await client.request(method, url, json=json)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPStatusError as exc:
        # The backend already wraps handled failures in an envelope; surface the
        # body if present, otherwise a generic message.
        try:
            return exc.response.json()
        except Exception:
            raise BackendError(f"Backend returned HTTP {exc.response.status_code}.") from exc
    except httpx.HTTPError as exc:
        raise BackendError(f"Could not reach the backend at {BACKEND_URL}: {exc}") from exc


async def get_system_status() -> dict[str, Any]:
    return await _request("GET", "/system/status")


async def get_fetchers() -> dict[str, Any]:
    return await _request("GET", "/fetchers")


async def post_fetch(payload: dict[str, Any]) -> dict[str, Any]:
    return await _request("POST", "/fetch", json=payload)


async def post_parse(payload: dict[str, Any]) -> dict[str, Any]:
    return await _request("POST", "/parse", json=payload)


async def post_benchmark(payload: dict[str, Any]) -> dict[str, Any]:
    return await _request("POST", "/benchmark", json=payload)
