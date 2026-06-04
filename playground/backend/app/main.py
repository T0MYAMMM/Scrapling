"""FastAPI application factory and entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.deps import get_engine
from app.api.routes import benchmark, fetch, parse, system, ws
from app.core.config import get_settings
from app.core.exceptions import PlaygroundError
from app.core.logging import configure_logging, get_logger
from app.schemas.fetch import ErrorInfo

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.numeric_log_level)
    logger.info("Starting %s v%s", settings.app_name, __version__)
    # Probe the engine eagerly so the first request is fast and startup logs
    # reveal which fetchers are available.
    get_engine()
    yield
    logger.info("Shutting down.")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.numeric_log_level)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Interactive testing & benchmarking UI for the Scrapling library.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_prefix = "/api"
    app.include_router(system.router, prefix=api_prefix)
    app.include_router(fetch.router, prefix=api_prefix)
    app.include_router(parse.router, prefix=api_prefix)
    app.include_router(benchmark.router, prefix=api_prefix)
    app.include_router(ws.router, prefix=api_prefix)

    @app.exception_handler(PlaygroundError)
    async def _playground_error_handler(_: Request, exc: PlaygroundError) -> JSONResponse:
        """Any uncaught typed error → the documented error envelope."""
        info = ErrorInfo(kind=exc.kind, message=exc.message, detail=exc.detail)
        return JSONResponse(status_code=200, content={"success": False, "error": info.model_dump()})

    @app.exception_handler(Exception)
    async def _unexpected_error_handler(_: Request, exc: Exception) -> JSONResponse:
        """Truly unexpected errors → kind=unknown, never a raw stack trace."""
        logger.exception("Unhandled error: %s", exc)
        info = ErrorInfo(kind="unknown", message="An unexpected error occurred.", detail=str(exc))  # type: ignore[arg-type]
        return JSONResponse(status_code=500, content={"success": False, "error": info.model_dump()})

    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        return {"service": settings.app_name, "version": __version__, "docs": "/docs"}

    return app


app = create_app()


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    cfg = get_settings()
    uvicorn.run("app.main:app", host=cfg.host, port=cfg.port, reload=cfg.debug)
