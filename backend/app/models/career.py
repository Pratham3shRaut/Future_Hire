"""Core engines: Career GPS, Job Readiness Score, Skill Gap Analysis.

These are the heart of the product. Each keeps a current snapshot plus history
rows so the frontend can render trends and deltas.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AppModel

if TYPE_CHECKING:
    pass


class CareerGPS(AppModel):
    """Current career navigation state for a user (one active row)."""

    __tablename__ = "career_gps"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    current_position: Mapped[str | None] = mapped_column(String(160))
    target_position: Mapped[str | None] = mapped_column(String(160))
    gap_percentage: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    estimated_timeline_days: Mapped[int] = mapped_column(Integer, default=0)
    recommended_actions: Mapped[list | None] = mapped_column(JSONB)
    milestones: Mapped[list | None] = mapped_column(JSONB)
    # placement probability per role: [{role, value, color}]
    placement_probability: Mapped[list | None] = mapped_column(JSONB)
    salary_current: Mapped[str | None] = mapped_column(String(64))
    salary_projected: Mapped[str | None] = mapped_column(String(64))
    salary_growth_pct: Mapped[float | None] = mapped_column(Float)

    snapshots: Mapped[list[CareerGPSSnapshot]] = relationship(
        back_populates="career_gps", cascade="all, delete-orphan"
    )


class CareerGPSSnapshot(AppModel):
    """Historical snapshot for improvement tracking over time."""

    __tablename__ = "career_gps_snapshots"

    career_gps_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("career_gps.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    gap_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    payload: Mapped[dict | None] = mapped_column(JSONB)  # full GPS state at this time

    career_gps: Mapped[CareerGPS] = relationship(back_populates="snapshots")


class JobReadinessScore(AppModel):
    """Job Readiness Score history. The newest row is the current score; older
    rows power the trend line on the dashboard."""

    __tablename__ = "job_readiness_scores"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)  # 0-100
    delta: Mapped[float] = mapped_column(Float, default=0.0)  # vs previous
    level: Mapped[str] = mapped_column(String(32), default="Beginner")
    days_to_target: Mapped[int | None] = mapped_column(Integer)
    top_percentile: Mapped[float | None] = mapped_column(Float)

    # Factor breakdown (each 0-100) — drives the "why" panel
    resume_quality: Mapped[float] = mapped_column(Float, default=0.0)
    projects_score: Mapped[float] = mapped_column(Float, default=0.0)
    github_activity: Mapped[float] = mapped_column(Float, default=0.0)
    skills_score: Mapped[float] = mapped_column(Float, default=0.0)
    roadmap_completion: Mapped[float] = mapped_column(Float, default=0.0)
    interview_performance: Mapped[float] = mapped_column(Float, default=0.0)
    application_activity: Mapped[float] = mapped_column(Float, default=0.0)
    communication_score: Mapped[float] = mapped_column(Float, default=0.0)

    factors: Mapped[dict | None] = mapped_column(JSONB)  # full weighted breakdown


class SkillGapAnalysis(AppModel):
    """Current vs required skills for the target role (radar-chart ready)."""

    __tablename__ = "skill_gap_analyses"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    target_role: Mapped[str] = mapped_column(String(160), nullable=False)
    # Radar series consumed directly by the frontend: [{skill, you, peers}]
    radar: Mapped[list | None] = mapped_column(JSONB)
    # Detailed gap rows: [{skill, importance, difficulty, learning_hours, priority}]
    gaps: Mapped[list | None] = mapped_column(JSONB)
    current_skills: Mapped[list | None] = mapped_column(JSONB)
    missing_skills: Mapped[list | None] = mapped_column(JSONB)
    overall_match_pct: Mapped[float] = mapped_column(Float, default=0.0)
    summary: Mapped[str | None] = mapped_column(Text)
