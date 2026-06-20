"""Onboarding service — persists onboarding inputs onto the user's profile and
flags the account as in-progress so the pipeline can run.
"""

from __future__ import annotations

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.onboarding.schemas import OnboardingSubmitRequest
from app.models.enums import OnboardingStatus
from app.models.user import Profile, User

logger = structlog.get_logger("onboarding.service")


class OnboardingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def submit(self, user: User, payload: OnboardingSubmitRequest) -> User:
        profile = user.profile
        if profile is None:
            profile = Profile(user_id=user.id)
            self.session.add(profile)

        profile.target_role = payload.target_role
        profile.expected_salary = payload.expected_salary
        profile.career_goal = payload.career_goal
        profile.github_url = str(payload.github_url) if payload.github_url else None
        profile.linkedin_url = str(payload.linkedin_url) if payload.linkedin_url else None
        profile.portfolio_url = str(payload.portfolio_url) if payload.portfolio_url else None
        profile.university = payload.university
        profile.graduation_year = payload.graduation_year

        user.onboarding_status = OnboardingStatus.IN_PROGRESS
        await self.session.commit()
        logger.info("onboarding_submitted", user_id=str(user.id), role=payload.target_role)
        return user
