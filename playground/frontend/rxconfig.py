"""Reflex configuration for the Scrapling Testing Playground frontend.

Port layout (see docker-compose.yml):
  * 3000  → Reflex frontend (Next.js)             — browser
  * 8000  → Reflex backend (state/event server)   — browser via ``api_url``
The FastAPI service is a *separate* container reached server-side via BACKEND_URL.
"""

from __future__ import annotations

import os

import reflex as rx

config = rx.Config(
    app_name="scrapling_playground",
    # Browser-facing URL of Reflex's own event backend. In docker we publish the
    # container's :8000 on host :8001 so it does not clash with FastAPI's :8000.
    api_url=os.environ.get("API_URL", "http://localhost:8001"),
    frontend_port=int(os.environ.get("FRONTEND_PORT", "3000")),
    backend_port=int(os.environ.get("BACKEND_PORT", "8000")),
    # Loosen CORS for self-hosted/dev usage.
    cors_allowed_origins=["*"],
    telemetry_enabled=False,
)
