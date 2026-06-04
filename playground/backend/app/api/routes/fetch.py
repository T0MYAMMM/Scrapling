"""Fetch route — run a single fetch with optional inline extraction rules."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_fetch_usecase
from app.schemas.fetch import FetchRequest, FetchResult
from app.usecases.run_fetch import RunFetchUseCase

router = APIRouter(tags=["fetch"])


@router.post("/fetch", response_model=FetchResult)
async def fetch(
    request: FetchRequest,
    usecase: RunFetchUseCase = Depends(get_fetch_usecase),
) -> FetchResult:
    """Execute a fetch. Handled failures return ``success=false`` with a typed error."""
    return await usecase.execute(request)
