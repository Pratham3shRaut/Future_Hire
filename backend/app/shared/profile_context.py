"""Gathers a user's signal bundle for the AI engines.

Every engine (Career GPS, Job Readiness, Skill Gap, Roadmap) needs the same
underlying picture of the user: target role, skills, and the latest resume /
GitHub signals. This centralizes that read so engines stay focused on their
own logic and prompt rendering.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.intelligence import GitHubSnapshot, ResumeAnalysis
from app.models.profile import Skill, UserSkill
from app.models.user import Profile, User


@dataclass(slots=True)
class ProfileContext:
    user_id: uuid.UUID
    full_name: str
    target_role: str
    expected_salary: str | None
    skills: list[str] = field(default_factory=list)
    skill_scores: dict[str, float] = field(default_factory=dict)
    resume_ats: float | None = None
    resume_impact: float | None = None
    missing_keywords: list[str] = field(default_factory=list)
    github_health: float | None = None

    def summary(self) -> str:
        parts = [
            f"Name: {self.full_name}",
            f"Target role: {self.target_role}",
            f"Skills: {', '.join(self.skills) or 'none recorded'}",
        ]
        if self.resume_ats is not None:
            parts.append(f"Resume ATS score: {self.resume_ats}")
        if self.missing_keywords:
            parts.append(f"Resume missing keywords: {', '.join(self.missing_keywords)}")
        if self.github_health is not None:
            parts.append(f"GitHub health: {self.github_health}")
        return "\n".join(parts)


async def build_profile_context(session: AsyncSession, user: User) -> ProfileContext:
    profile: Profile | None = user.profile
    target_role = (profile.target_role if profile else None) or "Software Engineer"

    skill_rows = (
        await session.execute(
            select(UserSkill, Skill)
            .join(Skill, Skill.id == UserSkill.skill_id)
            .where(UserSkill.user_id == user.id, UserSkill.is_deleted.is_(False))
        )
    ).all()
    skills = [s.name for _, s in skill_rows]
    skill_scores = {s.name: us.score for us, s in skill_rows}

    resume = await session.scalar(
        select(ResumeAnalysis)
        .where(ResumeAnalysis.user_id == user.id, ResumeAnalysis.is_deleted.is_(False))
        .order_by(ResumeAnalysis.created_at.desc())
    )
    github = await session.scalar(
        select(GitHubSnapshot)
        .where(GitHubSnapshot.user_id == user.id, GitHubSnapshot.is_deleted.is_(False))
        .order_by(GitHubSnapshot.captured_at.desc())
    )

    return ProfileContext(
        user_id=user.id,
        full_name=user.full_name,
        target_role=target_role,
        expected_salary=profile.expected_salary if profile else None,
        skills=skills,
        skill_scores=skill_scores,
        resume_ats=resume.ats_score if resume else None,
        resume_impact=resume.impact_score if resume else None,
        missing_keywords=(resume.missing_keywords or []) if resume else [],
        github_health=github.health_score if github else None,
    )
