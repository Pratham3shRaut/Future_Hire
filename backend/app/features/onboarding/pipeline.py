"""Onboarding analysis pipeline.

Runs the engine chain that populates a new user's dashboard:

    resume analysis → skill gap → career GPS → job readiness → initial roadmap

It owns its own DB session (so it works identically when called inline from a
FastAPI BackgroundTask or from the Celery worker). Each step is isolated: a
failure in one is logged and the pipeline continues, because every engine has a
heuristic fallback and partial results are better than none.
"""

from __future__ import annotations

import re
import uuid

import structlog
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.features.auth.repository import UserRepository
from app.features.career_gps.service import CareerGPSService
from app.features.github.service import GitHubIntelligenceService
from app.features.readiness.service import JobReadinessService
from app.features.resume.repository import ResumeUploadRepository
from app.features.resume.service import ResumeIntelligenceService
from app.features.roadmap.service import RoadmapService
from app.features.skill_gap.service import SkillGapService
from app.models.enums import OnboardingStatus
from app.models.intelligence import LinkedInProfile
from app.models.profile import Skill, UserSkill
from app.models.user import User

logger = structlog.get_logger("onboarding.pipeline")


async def run_pipeline(user_id: uuid.UUID) -> dict:
    completed: list[str] = []
    async with AsyncSessionLocal() as session:
        user = await UserRepository(session).get_with_profile(user_id)
        if user is None:
            logger.warning("pipeline_user_missing", user_id=str(user_id))
            return {"user_id": str(user_id), "error": "user_not_found"}

        await _set_status(session, user, OnboardingStatus.ANALYZING)
        target_role = (user.profile.target_role if user.profile else None) or "Software Engineer"

        # 1. Resume analysis (only if a resume was uploaded during onboarding).
        if await _has_resume(session, user_id):
            await _step(
                "resume_analysis",
                completed,
                ResumeIntelligenceService(session).analyze(user_id, target_role=target_role),
            )

        # 1b. Auto-connect GitHub / pre-seed LinkedIn from the links the user
        # already gave during onboarding — so the intel tabs are populated from
        # the start instead of asking for the same details again.
        github_username = _github_username(user.profile.github_url if user.profile else None)
        if github_username:
            await _step(
                "github_connect",
                completed,
                GitHubIntelligenceService(session).connect(user_id, github_username),
            )
        linkedin_url = user.profile.linkedin_url if user.profile else None
        if linkedin_url:
            await _step("linkedin_seed", completed, _seed_linkedin(session, user_id, linkedin_url))

        # 2-5. Engines that build on each other.
        await _step("skill_gap", completed, SkillGapService(session).generate(user))
        await _step("career_gps", completed, CareerGPSService(session).generate(user))
        await _step("job_readiness", completed, JobReadinessService(session).compute(user_id))
        await _step("initial_roadmap", completed, RoadmapService(session).generate_initial(user))

        await _set_status(session, user, OnboardingStatus.COMPLETED)

    logger.info("pipeline_complete", user_id=str(user_id), steps=completed)
    return {"user_id": str(user_id), "completed_steps": completed}


async def _step(name: str, completed: list[str], coro) -> None:
    try:
        await coro
        completed.append(name)
    except Exception:
        logger.exception("pipeline_step_failed", step=name)


async def _has_resume(session, user_id: uuid.UUID) -> bool:
    return await ResumeUploadRepository(session).latest(user_id) is not None


def _github_username(url: str | None) -> str | None:
    """Pull the username out of a github.com profile URL."""
    if not url:
        return None
    m = re.search(r"github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38})?)", url.strip())
    return m.group(1) if m else None


async def _seed_linkedin(session, user_id: uuid.UUID, url: str) -> None:
    """Create a LinkedIn profile from the onboarding URL (LinkedIn has no public
    API, so we can't fetch it — but we pre-fill the URL + the user's resume
    skills so the LinkedIn Intel tab opens populated instead of empty)."""
    existing = await session.scalar(
        select(LinkedInProfile).where(
            LinkedInProfile.user_id == user_id, LinkedInProfile.is_deleted.is_(False)
        )
    )
    if existing is not None:  # never clobber details the user entered themselves
        return
    skill_rows = (
        await session.execute(
            select(Skill.name)
            .join(UserSkill, UserSkill.skill_id == Skill.id)
            .where(UserSkill.user_id == user_id, UserSkill.is_deleted.is_(False))
        )
    ).all()
    skills = [name for (name,) in skill_rows]
    session.add(
        LinkedInProfile(
            user_id=user_id,
            profile_url=url,
            raw_skills=skills,
            linkedin_score=round(min(100.0, len(skills) * 3.0), 1),
            networking_score=0.0,
            optimization_suggestions=[
                "Add a specific, role-targeted headline.",
                "Write a 2-3 sentence summary highlighting impact.",
                "Grow your network — aim for 100+ relevant connections.",
            ],
        )
    )
    await session.commit()


async def _set_status(session, user: User, status: OnboardingStatus) -> None:
    user.onboarding_status = status
    await session.commit()
