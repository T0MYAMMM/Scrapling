"""Health, system status, and fetcher-catalog routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app import __version__
from app.api.deps import get_system_usecase
from app.schemas.system import FetcherCatalog, HealthResponse, SystemStatus
from app.usecases.get_system_status import GetSystemStatusUseCase

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness probe."""
    return HealthResponse(version=__version__)


@router.get("/system/status", response_model=SystemStatus)
async def system_status(
    usecase: GetSystemStatusUseCase = Depends(get_system_usecase),
) -> SystemStatus:
    """Worker health, Scrapling availability, and host resource metrics."""
    return usecase.status()


@router.get("/fetchers", response_model=FetcherCatalog)
async def fetchers(
    usecase: GetSystemStatusUseCase = Depends(get_system_usecase),
) -> FetcherCatalog:
    """Catalog of fetchers and their options for the UI."""
    return usecase.catalog()
