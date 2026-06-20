"""Achievements service — seeds the catalog, computes real activity metrics,
and unlocks achievements whose criteria are actually met.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.achievements.catalog import CATALOG
from app.models.application import Application
from app.models.enums import ApplicationStage, InterviewStatus
from app.models.intelligence import ResumeUpload
from app.models.interview import MockInterview
from app.models.profile import UserSkill
from app.models.roadmap import Achievement, Roadmap, UserAchievement
from app.models.user import Profile


class AchievementService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def ensure_catalog(self) -> dict[str, Achievement]:
        existing = {
            a.code: a for a in (await self.session.execute(select(Achievement))).scalars().all()
        }
        changed = False
        for d in CATALOG:
            row = existing.get(d.code)
            criteria = {"metric": d.metric, "gte": d.gte}
            if row is None:
                row = Achievement(
                    code=d.code,
                    name=d.name,
                    description=d.description,
                    icon=d.icon,
                    xp_reward=d.xp_reward,
                    criteria=criteria,
                )
                self.session.add(row)
                existing[d.code] = row
                changed = True
            else:
                # keep definitions in sync
                row.name, row.description, row.icon = d.name, d.description, d.icon
                row.xp_reward, row.criteria = d.xp_reward, criteria
        if changed:
            await self.session.flush()
        return existing

    async def _metrics(self, user_id: uuid.UUID) -> dict[str, float]:
        async def count(model, **extra) -> int:
            stmt = (
                select(func.count())
                .select_from(model)
                .where(model.user_id == user_id, model.is_deleted.is_(False))
            )
            for k, v in extra.items():
                stmt = stmt.where(getattr(model, k) == v)
            return await self.session.scalar(stmt) or 0

        profile = await self.session.scalar(
            select(Profile).where(Profile.user_id == user_id, Profile.is_deleted.is_(False))
        )
        roadmap_progress = await self.session.scalar(
            select(func.max(Roadmap.progress_pct)).where(
                Roadmap.user_id == user_id, Roadmap.is_deleted.is_(False)
            )
        )
        return {
            "resume_uploads": await count(ResumeUpload),
            "skills": await count(UserSkill),
            "applications": await count(Application),
            "offers": await count(Application, stage=ApplicationStage.OFFER),
            "interviews_completed": await count(MockInterview, status=InterviewStatus.COMPLETED),
            "roadmap_progress": float(roadmap_progress or 0),
            "streak_days": float(profile.streak_days if profile else 0),
        }

    async def evaluate(self, user_id: uuid.UUID) -> list[UserAchievement]:
        catalog = await self.ensure_catalog()
        metrics = await self._metrics(user_id)
        existing = {
            ua.achievement_id: ua
            for ua in (
                await self.session.execute(
                    select(UserAchievement).where(UserAchievement.user_id == user_id)
                )
            )
            .scalars()
            .all()
        }

        result: list[UserAchievement] = []
        for ach in catalog.values():
            criteria = ach.criteria or {}
            current = metrics.get(criteria.get("metric", ""), 0.0)
            target = float(criteria.get("gte", 1))
            unlocked = current >= target
            progress = min(100.0, round((current / target) * 100, 1)) if target else 0.0

            ua = existing.get(ach.id)
            if ua is None:
                ua = UserAchievement(user_id=user_id, achievement_id=ach.id)
                self.session.add(ua)
            ua.progress_pct = progress
            if unlocked and not ua.unlocked:
                ua.unlocked = True
                ua.unlocked_at = datetime.now(UTC)
            ua.achievement = ach
            result.append(ua)

        await self.session.commit()
        return result
