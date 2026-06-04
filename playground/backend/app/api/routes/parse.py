"""Parse route — apply extraction rules to a pasted HTML document."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_parse_usecase
from app.schemas.parse import ParseRequest, ParseResult
from app.usecases.run_parse import RunParseUseCase

router = APIRouter(tags=["parse"])


@router.post("/parse", response_model=ParseResult)
async def parse(
    request: ParseRequest,
    usecase: RunParseUseCase = Depends(get_parse_usecase),
) -> ParseResult:
    """Parse HTML with CSS / XPath / text / regex / find_all / adaptive rules."""
    return await usecase.execute(request)
