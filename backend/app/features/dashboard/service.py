"""Dashboard aggregation service.

Assembles the single dashboard payload by reading the latest engine outputs
(readiness score, career GPS, skill gap, active roadmap, missions, achievements)
with graceful fallbacks so a freshly-onboarded user still gets a coherent screen.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.features.dashboard.schemas import (
    AchievementItem,
    DashboardResponse,
    MissionItem,
    PlacementProbabilityItem,
    ReadinessWidget,
    RoadmapTaskItem,
    RoadmapWeek,
    SalaryWidget,
    SkillRadarItem,
    UserWidget,
)
from app.models.career import CareerGPS, JobReadinessScore, SkillGapAnalysis
from app.models.roadmap import (
    Roadmap,
    UserAchievement,
    WeeklyMission,
)
from app.models.user import User


def _initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    return "".join(p[0] for p in parts[:2]).upper() or "U"


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_dashboard(self, user: User) -> DashboardResponse:
        readiness = await self._latest_readiness(user.id)
        gps = await self._career_gps(user.id)
        skill_gap = await self._skill_gap(user.id)

        return DashboardResponse(
            user=self._user_widget(user),
            readiness=self._readiness_widget(readiness, gps),
            placement_probability=self._placement(gps),
            salary=self._salary(gps),
            skill_radar=self._radar(skill_gap),
            roadmap=await self._roadmap(user.id),
            missions=await self._missions(user.id),
            achievements=await self._achievements(user.id),
        )

    # ---- widgets --------------------------------------------------------- #
    def _user_widget(self, user: User) -> UserWidget:
        p = user.profile
        return UserWidget(
            name=user.full_name,
            initials=_initials(user.full_name),
            email=user.email,
            level=p.level if p else 1,
            xp=p.xp if p else 0,
            xp_to_next=p.xp_to_next if p else 1000,
            streak=p.streak_days if p else 0,
            target_role=p.target_role if p else None,
            expected_salary=p.expected_salary if p else None,
        )

    def _readiness_widget(
        self, r: JobReadinessScore | None, gps: CareerGPS | None
    ) -> ReadinessWidget:
        if r is None:
            return ReadinessWidget(score=0, delta=0, level="Not Assessed")
        return ReadinessWidget(
            score=round(r.score),
            delta=round(r.delta),
            level=r.level,
            days_to_target=r.days_to_target or (gps.estimated_timeline_days if gps else None),
            top_percentile=r.top_percentile,
        )

    def _placement(self, gps: CareerGPS | None) -> list[PlacementProbabilityItem]:
        if not gps or not gps.placement_probability:
            return []
        return [PlacementProbabilityItem(**item) for item in gps.placement_probability]

    def _salary(self, gps: CareerGPS | None) -> SalaryWidget:
        if not gps:
            return SalaryWidget()
        return SalaryWidget(
            current=gps.salary_current,
            projected=gps.salary_projected,
            growth=gps.salary_growth_pct,
        )

    def _radar(self, gap: SkillGapAnalysis | None) -> list[SkillRadarItem]:
        if not gap or not gap.radar:
            return []
        return [SkillRadarItem(**item) for item in gap.radar]

    async def _roadmap(self, user_id: uuid.UUID) -> list[RoadmapWeek]:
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
            return []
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
                RoadmapTaskItem(
                    name=task.name,
                    duration=task.duration,
                    priority=task.priority.value,
                )
            )
        return list(weeks.values())

    async def _missions(self, user_id: uuid.UUID) -> list[MissionItem]:
        rows = (
            (
                await self.session.execute(
                    select(WeeklyMission)
                    .where(
                        WeeklyMission.user_id == user_id,
                        WeeklyMission.is_deleted.is_(False),
                    )
                    .options(selectinload(WeeklyMission.progress))
                    .order_by(WeeklyMission.created_at.desc())
                    .limit(6)
                )
            )
            .scalars()
            .all()
        )
        return [
            MissionItem(
                id=str(m.id),
                name=m.name,
                xp=m.xp_reward,
                progress=round(m.progress.progress_pct) if m.progress else 0,
            )
            for m in rows
        ]

    async def _achievements(self, user_id: uuid.UUID) -> list[AchievementItem]:
        rows = (
            (
                await self.session.execute(
                    select(UserAchievement)
                    .where(
                        UserAchievement.user_id == user_id,
                        UserAchievement.is_deleted.is_(False),
                    )
                    .options(selectinload(UserAchievement.achievement))
                )
            )
            .scalars()
            .all()
        )
        return [AchievementItem(name=ua.achievement.name, unlocked=ua.unlocked) for ua in rows]

    # ---- queries --------------------------------------------------------- #
    async def _latest_readiness(self, user_id: uuid.UUID) -> JobReadinessScore | None:
        return await self.session.scalar(
            select(JobReadinessScore)
            .where(
                JobReadinessScore.user_id == user_id,
                JobReadinessScore.is_deleted.is_(False),
            )
            .order_by(JobReadinessScore.created_at.desc())
        )

    async def _career_gps(self, user_id: uuid.UUID) -> CareerGPS | None:
        return await self.session.scalar(
            select(CareerGPS).where(CareerGPS.user_id == user_id, CareerGPS.is_deleted.is_(False))
        )

    async def _skill_gap(self, user_id: uuid.UUID) -> SkillGapAnalysis | None:
        return await self.session.scalar(
            select(SkillGapAnalysis)
            .where(
                SkillGapAnalysis.user_id == user_id,
                SkillGapAnalysis.is_deleted.is_(False),
            )
            .order_by(SkillGapAnalysis.created_at.desc())
        )
