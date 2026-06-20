"""Aggregate API v1 router.

Each feature exposes an ``APIRouter`` named ``router``; they are mounted here
under ``/api/v1``.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.features.achievements.router import router as achievements_router
from app.features.applications.router import router as applications_router
from app.features.auth.router import router as auth_router
from app.features.career_gps.router import router as career_gps_router
from app.features.dashboard.router import router as dashboard_router
from app.features.diagnostics.router import router as diagnostics_router
from app.features.github.router import router as github_router
from app.features.interviews.router import router as interviews_router
from app.features.linkedin.router import router as linkedin_router
from app.features.market.router import router as market_router
from app.features.onboarding.router import router as onboarding_router
from app.features.opportunities.router import router as opportunities_router
from app.features.projects.router import router as projects_router
from app.features.readiness.router import router as readiness_router
from app.features.recruiter.router import router as recruiter_router
from app.features.resume.router import router as resume_router
from app.features.roadmap.router import router as roadmap_router
from app.features.skill_gap.router import router as skill_gap_router

api_router = APIRouter()

# Identity & onboarding
api_router.include_router(auth_router)
api_router.include_router(onboarding_router)
api_router.include_router(dashboard_router)

# Source intelligence
api_router.include_router(resume_router)
api_router.include_router(github_router)
api_router.include_router(linkedin_router)

# Career engines
api_router.include_router(career_gps_router)
api_router.include_router(readiness_router)
api_router.include_router(skill_gap_router)
api_router.include_router(roadmap_router)

# Growth & practice
api_router.include_router(projects_router)
api_router.include_router(recruiter_router)
api_router.include_router(interviews_router)
api_router.include_router(achievements_router)

# Job search & market
api_router.include_router(applications_router)
api_router.include_router(opportunities_router)
api_router.include_router(market_router)

# Diagnostics
api_router.include_router(diagnostics_router)
