"""Reusable pagination / filtering / sorting primitives.

`PageParams` is a FastAPI dependency capturing `?page=&page_size=&sort=&order=`.
`paginate()` runs a `count` + windowed `select` against an AsyncSession and
returns rows plus a populated `PageMeta`.
"""

from __future__ import annotations

from typing import Literal, TypeVar

from fastapi import Query
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import PageMeta

T = TypeVar("T")


class PageParams:
    def __init__(
        self,
        page: int = Query(1, ge=1, description="1-based page number"),
        page_size: int = Query(20, ge=1, le=100, description="Items per page"),
        sort: str | None = Query(None, description="Column to sort by"),
        order: Literal["asc", "desc"] = Query("desc"),
    ) -> None:
        self.page = page
        self.page_size = page_size
        self.sort = sort
        self.order = order

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


async def paginate(
    session: AsyncSession,
    stmt: Select,
    params: PageParams,
    request_id: str | None = None,
) -> tuple[list, PageMeta]:
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = (
        (await session.execute(stmt.offset(params.offset).limit(params.page_size))).scalars().all()
    )
    total_pages = (total + params.page_size - 1) // params.page_size if total else 0
    meta = PageMeta(
        request_id=request_id,
        page=params.page,
        page_size=params.page_size,
        total=total,
        total_pages=total_pages,
        has_next=params.page < total_pages,
        has_prev=params.page > 1,
    )
    return list(rows), meta
