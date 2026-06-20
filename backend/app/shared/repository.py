"""Generic async repository implementing the Repository pattern.

Feature repositories subclass `BaseRepository[Model]` and add query methods
specific to their aggregate. Soft-deleted rows are transparently excluded from
reads unless ``include_deleted=True``.

The Unit-of-Work boundary is the request-scoped `AsyncSession` (see
`app.core.database.get_db`); repositories never commit on their own unless the
caller asks — services own transaction control.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import AppModel

ModelT = TypeVar("ModelT", bound=AppModel)


class BaseRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ---- read helpers ---------------------------------------------------- #
    def _base_select(self, include_deleted: bool = False) -> Select:
        stmt = select(self.model)
        if not include_deleted:
            stmt = stmt.where(self.model.is_deleted.is_(False))
        return stmt

    async def get(self, id_: uuid.UUID, *, include_deleted: bool = False) -> ModelT | None:
        stmt = self._base_select(include_deleted).where(self.model.id == id_)
        return await self.session.scalar(stmt)

    async def get_by(self, **filters: Any) -> ModelT | None:
        stmt = self._base_select()
        for key, value in filters.items():
            stmt = stmt.where(getattr(self.model, key) == value)
        return await self.session.scalar(stmt)

    async def list(
        self,
        *,
        limit: int | None = None,
        offset: int = 0,
        order_by: Any = None,
        **filters: Any,
    ) -> Sequence[ModelT]:
        stmt = self._base_select()
        for key, value in filters.items():
            stmt = stmt.where(getattr(self.model, key) == value)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        else:
            stmt = stmt.order_by(self.model.created_at.desc())
        if limit is not None:
            stmt = stmt.limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count(self, **filters: Any) -> int:
        stmt = select(func.count()).select_from(self.model).where(self.model.is_deleted.is_(False))
        for key, value in filters.items():
            stmt = stmt.where(getattr(self.model, key) == value)
        return await self.session.scalar(stmt) or 0

    async def exists(self, **filters: Any) -> bool:
        return await self.get_by(**filters) is not None

    # ---- write helpers --------------------------------------------------- #
    def add(self, obj: ModelT) -> ModelT:
        self.session.add(obj)
        return obj

    async def create(self, **values: Any) -> ModelT:
        obj = self.model(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, obj: ModelT, **values: Any) -> ModelT:
        for key, value in values.items():
            setattr(obj, key, value)
        await self.session.flush()
        return obj

    async def soft_delete(self, obj: ModelT) -> None:
        obj.is_deleted = True
        obj.deleted_at = datetime.now(UTC)
        await self.session.flush()

    async def hard_delete(self, obj: ModelT) -> None:
        await self.session.delete(obj)
        await self.session.flush()
