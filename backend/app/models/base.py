"""Reusable ORM mixins shared by every table.

Every model inherits:
  * UUID primary key (`id`)
  * `created_at` / `updated_at` timestamps (DB-side defaults)
  * soft delete (`deleted_at` + `is_deleted`)
  * audit columns (`created_by` / `updated_by`)

`AppModel` bundles all of them and auto-derives a snake_case table name.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from app.core.database import Base

_CAMEL_RE = re.compile(r"(?<!^)(?=[A-Z])")


class UUIDPrimaryKeyMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SoftDeleteMixin:
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False, index=True
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuditMixin:
    @declared_attr
    def created_by(cls) -> Mapped[uuid.UUID | None]:
        return mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))

    @declared_attr
    def updated_by(cls) -> Mapped[uuid.UUID | None]:
        return mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))


class AppModel(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """Base class for all domain tables (UUID PK + timestamps + soft delete)."""

    __abstract__ = True

    @declared_attr.directive
    def __tablename__(cls) -> str:
        # CareerGPS -> career_gps ; ResumeUpload -> resume_uploads
        name = _CAMEL_RE.sub("_", cls.__name__).lower()
        return name if name.endswith("s") else f"{name}s"
