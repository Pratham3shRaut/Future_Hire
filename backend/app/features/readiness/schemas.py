"""Job Readiness schemas (camelCase) — readiness widget + factor breakdown +
trend, for the Job Readiness Score screen.
"""

from __future__ import annotations

from datetime import datetime

from app.features.dashboard.schemas import CamelModel


class FactorBreakdown(CamelModel):
    resume_quality: float
    projects: float
    github_activity: float
    skills: float
    roadmap_completion: float
    interview_performance: float
    application_activity: float
    communication: float


class ReadinessOut(CamelModel):
    score: int
    delta: int
    level: str
    days_to_target: int | None = None
    top_percentile: float | None = None
    factors: FactorBreakdown


class ReadinessTrendPoint(CamelModel):
    date: datetime
    score: float
