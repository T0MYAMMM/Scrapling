"""Schemas for the standalone parser playground endpoint."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.fetch import ErrorInfo, ExtractionRule, RuleResult


class ParseRequest(BaseModel):
    """Parse pasted HTML (or HTML carried over from a previous fetch result)."""

    model_config = ConfigDict(extra="forbid")

    html: str = Field(..., min_length=1, description="Raw HTML document to parse")
    base_url: str = Field(
        default="https://example.com",
        description="Base URL used to resolve relative links / adaptive domain.",
    )
    rules: list[ExtractionRule] = Field(default_factory=list)


class ParseResult(BaseModel):
    success: bool
    error: ErrorInfo | None = None
    rules: list[RuleResult] = Field(default_factory=list)
    elapsed_ms: float = 0.0
