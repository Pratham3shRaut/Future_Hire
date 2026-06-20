"""Onboarding schemas — the data collected by the onboarding flow screen."""

from __future__ import annotations

from pydantic import Field, HttpUrl

from app.features.dashboard.schemas import CamelModel
from app.models.enums import OnboardingStatus


class OnboardingSubmitRequest(CamelModel):
    target_role: str = Field(min_length=2, max_length=160)
    expected_salary: str | None = Field(default=None, max_length=64)
    career_goal: str | None = Field(default=None, max_length=2000)
    github_url: HttpUrl | None = None
    linkedin_url: HttpUrl | None = None
    portfolio_url: HttpUrl | None = None
    university: str | None = Field(default=None, max_length=255)
    graduation_year: int | None = Field(default=None, ge=1990, le=2100)


class OnboardingStatusOut(CamelModel):
    status: OnboardingStatus
    target_role: str | None = None
    analysis_ready: bool
