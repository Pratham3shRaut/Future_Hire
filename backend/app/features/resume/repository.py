"""Repositories for the resume aggregate."""

from __future__ import annotations

import uuid

from sqlalchemy import select, update

from app.models.intelligence import ResumeAnalysis, ResumeUpload
from app.shared.repository import BaseRepository


class ResumeUploadRepository(BaseRepository[ResumeUpload]):
    model = ResumeUpload

    async def next_version(self, user_id: uuid.UUID) -> int:
        current = await self.count(user_id=user_id)
        return current + 1

    async def latest(self, user_id: uuid.UUID) -> ResumeUpload | None:
        return await self.session.scalar(
            select(ResumeUpload)
            .where(ResumeUpload.user_id == user_id, ResumeUpload.is_deleted.is_(False))
            .order_by(ResumeUpload.version.desc())
        )

    async def clear_primary(self, user_id: uuid.UUID) -> None:
        await self.session.execute(
            update(ResumeUpload).where(ResumeUpload.user_id == user_id).values(is_primary=False)
        )


class ResumeAnalysisRepository(BaseRepository[ResumeAnalysis]):
    model = ResumeAnalysis

    async def latest_for_user(self, user_id: uuid.UUID) -> ResumeAnalysis | None:
        return await self.session.scalar(
            select(ResumeAnalysis)
            .where(
                ResumeAnalysis.user_id == user_id,
                ResumeAnalysis.is_deleted.is_(False),
            )
            .order_by(ResumeAnalysis.created_at.desc())
        )
