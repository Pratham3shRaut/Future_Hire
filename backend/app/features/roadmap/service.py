"""Roadmap engine — generates a week-bucketed action plan.

AI-generated via the gateway. The no-AI fallback builds weeks strictly from the
user's *real* skill gaps (one focus area per week) — it does not invent generic
filler tasks. With no gaps and no AI key, no roadmap is produced (the UI shows
an empty state prompting the user to run analysis / add a Gemini key).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.gateway import ai_gateway
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.career import SkillGapAnalysis
from app.models.enums import Priority, RoadmapHorizon, TaskStatus
from app.models.roadmap import Roadmap, RoadmapTask
from app.models.user import User
from app.shared.profile_context import build_profile_context

logger = structlog.get_logger("roadmap.service")

_HORIZON_WEEKS = 4


class RoadmapService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def generate_initial(self, user: User) -> Roadmap:
        ctx = await build_profile_context(self.session, user)
        gap = await self.session.scalar(
            select(SkillGapAnalysis)
            .where(SkillGapAnalysis.user_id == user.id, SkillGapAnalysis.is_deleted.is_(False))
            .order_by(SkillGapAnalysis.created_at.desc())
        )
        gap_skills = [g["skill"] for g in (gap.gaps or [])] if gap else []

        weeks = await self._ai_weeks(ctx.target_role, gap_skills, ctx.missing_keywords)
        if weeks is None:
            weeks = self._weeks_from_gaps(gap_skills, ctx.missing_keywords)

        if not weeks:
            raise BusinessRuleError(
                "Not enough signal to build a roadmap yet. Add skills / upload a "
                "resume, or configure an AI key, then try again."
            )

        await self.session.execute(
            update(Roadmap)
            .where(Roadmap.user_id == user.id, Roadmap.is_active.is_(True))
            .values(is_active=False)
        )
        roadmap = Roadmap(
            user_id=user.id,
            title=f"Plan → {ctx.target_role}",
            horizon=RoadmapHorizon.NINETY_DAY,
            target_role=ctx.target_role,
            is_active=True,
            progress_pct=0.0,
            estimated_outcome=None,
        )
        self.session.add(roadmap)
        await self.session.flush()

        order = 0
        for wk_num, week in enumerate(weeks, start=1):
            status = (
                TaskStatus.IN_PROGRESS
                if week.get("status") == "in_progress"
                else TaskStatus.UPCOMING
            )
            for t in week.get("tasks", []):
                self.session.add(
                    RoadmapTask(
                        roadmap_id=roadmap.id,
                        user_id=user.id,
                        week_number=wk_num,
                        week_title=week.get("title"),
                        name=t["name"],
                        duration=t.get("duration"),
                        priority=_safe_priority(t.get("priority")),
                        status=status,
                        order_index=order,
                    )
                )
                order += 1
        await self.session.commit()
        logger.info("roadmap_generated", user_id=str(user.id), weeks=len(weeks))
        return await self.get_active(user.id)

    async def get_active(self, user_id: uuid.UUID) -> Roadmap:
        roadmap = await self.session.scalar(
            select(Roadmap)
            .where(
                Roadmap.user_id == user_id,
                Roadmap.is_active.is_(True),
                Roadmap.is_deleted.is_(False),
            )
            .options(selectinload(Roadmap.tasks))
            .order_by(Roadmap.created_at.desc())
        )
        if not roadmap:
            raise NotFoundError("No active roadmap. Generate one first.")
        return roadmap

    async def toggle_task(self, user_id: uuid.UUID, task_id: uuid.UUID, completed: bool) -> Roadmap:
        task = await self.session.scalar(
            select(RoadmapTask).where(
                RoadmapTask.id == task_id,
                RoadmapTask.user_id == user_id,
                RoadmapTask.is_deleted.is_(False),
            )
        )
        if not task:
            raise NotFoundError("Task not found.")
        task.status = TaskStatus.COMPLETED if completed else TaskStatus.UPCOMING
        task.completed_at = datetime.now(UTC) if completed else None
        await self.session.flush()
        await self._recompute_progress(task.roadmap_id)
        await self.session.commit()
        return await self.get_active(user_id)

    async def _recompute_progress(self, roadmap_id: uuid.UUID) -> None:
        tasks = (
            (
                await self.session.execute(
                    select(RoadmapTask).where(
                        RoadmapTask.roadmap_id == roadmap_id,
                        RoadmapTask.is_deleted.is_(False),
                    )
                )
            )
            .scalars()
            .all()
        )
        if not tasks:
            return
        done = sum(1 for t in tasks if t.status is TaskStatus.COMPLETED)
        pct = round(done / len(tasks) * 100, 1)
        await self.session.execute(
            update(Roadmap).where(Roadmap.id == roadmap_id).values(progress_pct=pct)
        )

    # ------------------------------------------------------------------ #
    async def _ai_weeks(
        self, target_role: str, gap_skills: list[str], missing: list[str]
    ) -> list[dict] | None:
        if not ai_gateway.providers:
            return None
        try:
            result = await ai_gateway.complete_template(
                "roadmap_generator",
                feature="roadmap",
                target_role=target_role,
                gaps=", ".join(gap_skills) or "none recorded",
                missing=", ".join(missing) or "none",
                weeks=_HORIZON_WEEKS,
            )
            weeks = result.json().get("weeks")
            return weeks if isinstance(weeks, list) and weeks else None
        except Exception as exc:
            logger.warning("roadmap_ai_failed", error=str(exc))
            return None

    @staticmethod
    def _weeks_from_gaps(gap_skills: list[str], missing: list[str]) -> list[dict]:
        """One focus area per week, derived only from real gaps. No filler."""
        focus = [*gap_skills, *missing]
        seen: list[str] = []
        for f in focus:
            if f not in seen:
                seen.append(f)
        seen = seen[:_HORIZON_WEEKS]
        weeks = []
        for i, skill in enumerate(seen):
            weeks.append(
                {
                    "title": f"Close the {skill} gap",
                    "status": "in_progress" if i == 0 else "upcoming",
                    "tasks": [
                        {
                            "name": f"Build a small project that exercises {skill}",
                            "duration": None,
                            "priority": "high",
                        },
                    ],
                }
            )
        return weeks


def _safe_priority(value) -> Priority:
    try:
        return Priority(value) if value else Priority.MED
    except ValueError:
        return Priority.MED


def to_out(roadmap: Roadmap):
    from app.features.dashboard.schemas import RoadmapTaskItem, RoadmapWeek
    from app.features.roadmap.schemas import RoadmapOut

    weeks: dict[int, RoadmapWeek] = {}
    for task in sorted(roadmap.tasks, key=lambda t: (t.week_number, t.order_index)):
        wk = weeks.get(task.week_number)
        if wk is None:
            wk = RoadmapWeek(
                week=f"Week {task.week_number}",
                title=task.week_title or "",
                status=task.status.value,
                tasks=[],
            )
            weeks[task.week_number] = wk
        wk.tasks.append(
            RoadmapTaskItem(name=task.name, duration=task.duration, priority=task.priority.value)
        )
    return RoadmapOut(
        id=roadmap.id,
        title=roadmap.title,
        horizon=roadmap.horizon.value,
        target_role=roadmap.target_role,
        progress_pct=roadmap.progress_pct,
        estimated_outcome=roadmap.estimated_outcome,
        weeks=list(weeks.values()),
    )
