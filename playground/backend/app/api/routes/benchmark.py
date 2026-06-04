"""Benchmark route — N runs across one or more fetchers with latency stats."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_benchmark_usecase
from app.schemas.benchmark import BenchmarkRequest, BenchmarkResult
from app.usecases.run_benchmark import RunBenchmarkUseCase

router = APIRouter(tags=["benchmark"])


@router.post("/benchmark", response_model=BenchmarkResult)
async def benchmark(
    request: BenchmarkRequest,
    usecase: RunBenchmarkUseCase = Depends(get_benchmark_usecase),
) -> BenchmarkResult:
    """Run a performance benchmark comparing fetchers on the same URL."""
    return await usecase.execute(request)
