"""Consistent API response envelope.

Every successful endpoint returns:

    {"success": true, "data": <payload>, "meta": {...}, "error": null}

Every error (via the handlers in `exceptions.py`) returns:

    {"success": false, "data": null, "meta": {...}, "error": {...}}

This single shape lets the frontend handle all responses uniformly.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ResponseMeta(BaseModel):
    request_id: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[dict[str, Any]] | None = None


class APIResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T | None = None
    error: ErrorDetail | None = None
    meta: ResponseMeta = Field(default_factory=ResponseMeta)


class PageMeta(ResponseMeta):
    page: int
    page_size: int
    total: int
    total_pages: int
    has_next: bool
    has_prev: bool


class PaginatedResponse(BaseModel, Generic[T]):
    success: bool = True
    data: list[T]
    error: ErrorDetail | None = None
    meta: PageMeta


def ok(data: Any = None, request_id: str | None = None) -> dict[str, Any]:
    """Build a success envelope as a plain dict (handlers / tests)."""
    return APIResponse(data=data, meta=ResponseMeta(request_id=request_id)).model_dump(mode="json")
