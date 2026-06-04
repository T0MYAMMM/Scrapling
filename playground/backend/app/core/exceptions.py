"""Typed exception hierarchy.

Every failure that can be surfaced to the UI is modelled here so the API can
translate it into the documented error envelope (``kind`` + ``message``) instead
of leaking a stack trace (PRD N4).
"""

from __future__ import annotations

from enum import Enum


class ErrorKind(str, Enum):
    """Stable, UI-facing error categories."""

    ANTI_BOT_BLOCK = "anti_bot_block"
    TIMEOUT = "timeout"
    PROXY_ERROR = "proxy_error"
    CONNECTION_ERROR = "connection_error"
    INVALID_SELECTOR = "invalid_selector"
    INVALID_REQUEST = "invalid_request"
    ENGINE_UNAVAILABLE = "engine_unavailable"
    UNKNOWN = "unknown"


class PlaygroundError(Exception):
    """Base class for all expected, user-facing errors."""

    kind: ErrorKind = ErrorKind.UNKNOWN

    def __init__(self, message: str, *, detail: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail


class AntiBotBlockError(PlaygroundError):
    kind = ErrorKind.ANTI_BOT_BLOCK


class TimeoutError_(PlaygroundError):
    kind = ErrorKind.TIMEOUT


class ProxyError(PlaygroundError):
    kind = ErrorKind.PROXY_ERROR


class ConnectionError_(PlaygroundError):
    kind = ErrorKind.CONNECTION_ERROR


class InvalidSelectorError(PlaygroundError):
    kind = ErrorKind.INVALID_SELECTOR


class InvalidRequestError(PlaygroundError):
    kind = ErrorKind.INVALID_REQUEST


class EngineUnavailableError(PlaygroundError):
    """Raised when an optional dependency (e.g. browser fetchers) is missing."""

    kind = ErrorKind.ENGINE_UNAVAILABLE
