"""WebSocket route — stream fetch progress, logs, and the final result.

Lets the UI show live feedback during slow browser fetches instead of a single
blocking POST.
"""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.api.deps import get_fetch_usecase
from app.core.logging import get_logger
from app.schemas.fetch import FetchRequest
from app.schemas.system import WsEvent

logger = get_logger(__name__)

router = APIRouter()


async def _send(ws: WebSocket, event: str, data: object) -> None:
    await ws.send_text(WsEvent(event=event, data=data).model_dump_json())


@router.websocket("/ws/fetch")
async def ws_fetch(websocket: WebSocket) -> None:
    """Accept a ``FetchRequest`` frame, stream progress, then the final result."""
    await websocket.accept()
    usecase = get_fetch_usecase()
    try:
        while True:
            payload = await websocket.receive_json()
            try:
                request = FetchRequest.model_validate(payload)
            except ValidationError as exc:
                await _send(websocket, "error", {"kind": "invalid_request", "message": exc.errors()})
                continue

            await _send(websocket, "log", f"Dispatching {request.fetcher.value} fetch → {request.url}")
            await _send(websocket, "progress", {"stage": "fetching"})

            result = await usecase.execute(request)

            if result.success:
                await _send(websocket, "progress", {"stage": "done"})
                await _send(websocket, "result", result.model_dump())
            else:
                await _send(websocket, "error", result.error.model_dump() if result.error else None)
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected.")
    except Exception as exc:  # noqa: BLE001 - never crash the socket loop
        logger.exception("WebSocket error: %s", exc)
        try:
            await _send(websocket, "error", {"kind": "unknown", "message": str(exc)})
        except Exception:  # pragma: no cover
            pass
