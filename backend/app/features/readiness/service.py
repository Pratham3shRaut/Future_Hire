"""Job Readiness engine — a transparent, factor-weighted 0-100 score.

Deterministic by design: the score must be explainable ("why is it 72?") and
reproducible, so it is computed from concrete signals rather than an LLM. Each
run appends a history row to power the dashboard trend + delta.
"""

from __future__ import annotations

import uuid

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application
from app.models.career import CareerGPS, JobReadinessScore
from app.models.intelligence import GitHubSnapshot, ResumeAnalysis
from app.models.interview import MockInterview
from app.models.profile import Project, UserSkill
from app.models.roadmap import Roadmap

logger = structlog.get_logger("readiness.service")

# Factor weights (sum to 1.0) — the product's readiness rubric.
WEIGHTS = {
    "resume_quality": 0.20,
    "projects": 0.12,
    "github_activity": 0.13,
    "skills": 0.15,
    "roadmap_completion": 0.10,
    "interview_performance": 0.12,
    "application_activity": 0.08,
    "communication": 0.10,
}

LEVELS = [
    (85, "Job Ready"),
    (70, "Intermediate"),
    (50, "Developing"),
    (0, "Beginner"),
]


class JobReadinessService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def compute(self, user_id: uuid.UUID) -> JobReadinessScore:
        factors = await self._factors(user_id)
        score = round(sum(WEIGHTS[k] * v for k, v in factors.items()), 1)
        level = next(name for threshold, name in LEVELS if score >= threshold)

        previous = await self._latest(user_id)
        delta = round(score - previous.score, 1) if previous else 0.0

        gps = await self.session.scalar(
            select(CareerGPS).where(CareerGPS.user_id == user_id, CareerGPS.is_deleted.is_(False))
        )
        percentile = await self._percentile(score)

        row = JobReadinessScore(
            user_id=user_id,
            score=score,
            delta=delta,
            level=level,
            days_to_target=gps.estimated_timeline_days if gps else None,
            top_percentile=percentile,
            factors=factors,
            # Map logical factor keys -> model column names.
            resume_quality=factors["resume_quality"],
            projects_score=factors["projects"],
            github_activity=factors["github_activity"],
            skills_score=factors["skills"],
            roadmap_completion=factors["roadmap_completion"],
            interview_performance=factors["interview_performance"],
            application_activity=factors["application_activity"],
            communication_score=factors["communication"],
        )
        self.session.add(row)
        await self.session.commit()
        logger.info("readiness_computed", user_id=str(user_id), score=score, delta=delta)
        return row

    async def latest(self, user_id: uuid.UUID) -> JobReadinessScore | None:
        return await self._latest(user_id)

    async def trend(self, user_id: uuid.UUID, limit: int = 30) -> list[JobReadinessScore]:
        rows = (
            (
                await self.session.execute(
                    select(JobReadinessScore)
                    .where(
                        JobReadinessScore.user_id == user_id,
                        JobReadinessScore.is_deleted.is_(False),
                    )
                    .order_by(JobReadinessScore.created_at.desc())
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return list(reversed(rows))

    # ------------------------------------------------------------------ #
    async def _factors(self, user_id: uuid.UUID) -> dict[str, float]:
        resume = await self.session.scalar(
            select(ResumeAnalysis)
            .where(ResumeAnalysis.user_id == user_id, ResumeAnalysis.is_deleted.is_(False))
            .order_by(ResumeAnalysis.created_at.desc())
        )
        github = await self.session.scalar(
            select(GitHubSnapshot)
            .where(GitHubSnapshot.user_id == user_id, GitHubSnapshot.is_deleted.is_(False))
            .order_by(GitHubSnapshot.captured_at.desc())
        )
        roadmap = await self.session.scalar(
            select(Roadmap)
            .where(
                Roadmap.user_id == user_id,
                Roadmap.is_active.is_(True),
                Roadmap.is_deleted.is_(False),
            )
            .order_by(Roadmap.created_at.desc())
        )
        project_count = await self._count(Project, user_id)
        skill_count = await self._count(UserSkill, user_id)
        app_count = await self._count(Application, user_id)

        interview_avg = await self.session.scalar(
            select(func.avg(MockInterview.overall_score)).where(
                MockInterview.user_id == user_id,
                MockInterview.overall_score.isnot(None),
                MockInterview.is_deleted.is_(False),
            )
        )
        comm_avg = await self.session.scalar(
            select(func.avg(MockInterview.communication_score)).where(
                MockInterview.user_id == user_id,
                MockInterview.communication_score.isnot(None),
                MockInterview.is_deleted.is_(False),
            )
        )

        return {
            "resume_quality": float(resume.ats_score) if resume and resume.ats_score else 0.0,
            "projects": min(100.0, project_count * 25.0),
            "github_activity": float(github.health_score) if github else 0.0,
            "skills": min(100.0, skill_count * 8.0),
            "roadmap_completion": float(roadmap.progress_pct) if roadmap else 0.0,
            "interview_performance": float(interview_avg or 0.0),
            "application_activity": min(100.0, app_count * 10.0),
            "communication": float(comm_avg) if comm_avg else 60.0,
        }

    async def _count(self, model, user_id: uuid.UUID) -> int:
        return (
            await self.session.scalar(
                select(func.count())
                .select_from(model)
                .where(model.user_id == user_id, model.is_deleted.is_(False))
            )
            or 0
        )

    async def _latest(self, user_id: uuid.UUID) -> JobReadinessScore | None:
        return await self.session.scalar(
            select(JobReadinessScore)
            .where(
                JobReadinessScore.user_id == user_id,
                JobReadinessScore.is_deleted.is_(False),
            )
            .order_by(JobReadinessScore.created_at.desc())
        )

    async def _percentile(self, score: float) -> float:
        """Top-percentile vs the latest score of every user (lower = better)."""
        subq = (
            select(
                JobReadinessScore.user_id,
                func.max(JobReadinessScore.created_at).label("ts"),
            )
            .where(JobReadinessScore.is_deleted.is_(False))
            .group_by(JobReadinessScore.user_id)
            .subquery()
        )
        total = await self.session.scalar(select(func.count()).select_from(subq)) or 0
        if total == 0:
            return 50.0
        better = (
            await self.session.scalar(
                select(func.count())
                .select_from(JobReadinessScore)
                .join(
                    subq,
                    (JobReadinessScore.user_id == subq.c.user_id)
                    & (JobReadinessScore.created_at == subq.c.ts),
                )
                .where(JobReadinessScore.score > score)
            )
            or 0
        )
        return round((better / total) * 100, 1)
