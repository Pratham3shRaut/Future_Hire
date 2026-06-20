"""Recruiter Simulation, Mock Interview Center, and AI Project Recommendations."""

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
from sqlalchemy import (
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AppModel
from app.models.enums import (
    Difficulty,
    InterviewStatus,
    InterviewType,
    RecruiterMode,
)

if TYPE_CHECKING:
    pass


class RecruiterSimulation(AppModel):
    """A simulated recruiter screen (Startup / MNC / FAANG persona)."""

    __tablename__ = "recruiter_simulations"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    mode: Mapped[RecruiterMode] = mapped_column(
        SQLEnum(RecruiterMode, name="recruiter_mode"), nullable=False
    )
    persona_company: Mapped[str | None] = mapped_column(String(160))
    tone: Mapped[str | None] = mapped_column(String(120))
    hire_probability: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    strengths: Mapped[list | None] = mapped_column(JSONB)
    weaknesses: Mapped[list | None] = mapped_column(JSONB)
    risk_factors: Mapped[list | None] = mapped_column(JSONB)
    suggestions: Mapped[str | None] = mapped_column(Text)
    raw_ai_response: Mapped[dict | None] = mapped_column(JSONB)


class MockInterview(AppModel):
    """A mock interview session (technical / behavioral / HR / system design)."""

    __tablename__ = "mock_interviews"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    interview_type: Mapped[InterviewType] = mapped_column(
        SQLEnum(InterviewType, name="interview_type"), nullable=False
    )
    topic: Mapped[str | None] = mapped_column(String(255))  # "React", "Chat App"
    difficulty: Mapped[Difficulty] = mapped_column(
        SQLEnum(Difficulty, name="interview_difficulty"),
        default=Difficulty.MEDIUM,
        nullable=False,
    )
    status: Mapped[InterviewStatus] = mapped_column(
        SQLEnum(InterviewStatus, name="interview_status"),
        default=InterviewStatus.IN_PROGRESS,
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)

    # Scores (0-100)
    overall_score: Mapped[float | None] = mapped_column(Float)
    technical_score: Mapped[float | None] = mapped_column(Float)
    communication_score: Mapped[float | None] = mapped_column(Float)
    confidence_score: Mapped[float | None] = mapped_column(Float)
    overall_rating: Mapped[str | None] = mapped_column(String(32))
    feedback: Mapped[str | None] = mapped_column(Text)
    transcript: Mapped[list | None] = mapped_column(JSONB)

    questions: Mapped[list[InterviewQuestion]] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )


class InterviewQuestion(AppModel):
    __tablename__ = "interview_questions"

    interview_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("mock_interviews.id", ondelete="CASCADE"), index=True
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(String(64))
    expected_points: Mapped[list | None] = mapped_column(JSONB)

    interview: Mapped[MockInterview] = relationship(back_populates="questions")
    response: Mapped[InterviewResponse | None] = relationship(
        back_populates="question", uselist=False, cascade="all, delete-orphan"
    )


class InterviewResponse(AppModel):
    __tablename__ = "interview_responses"

    question_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("interview_questions.id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    answer_text: Mapped[str | None] = mapped_column(Text)
    audio_s3_key: Mapped[str | None] = mapped_column(String(512))
    score: Mapped[float | None] = mapped_column(Float)
    feedback: Mapped[str | None] = mapped_column(Text)

    question: Mapped[InterviewQuestion] = relationship(back_populates="response")


class ProjectRecommendation(AppModel):
    """AI-generated portfolio project blueprint."""

    __tablename__ = "project_recommendations"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    problem_statement: Mapped[str | None] = mapped_column(Text)
    impact: Mapped[str | None] = mapped_column(Text)
    features: Mapped[list | None] = mapped_column(JSONB)
    tech_stack: Mapped[list | None] = mapped_column(JSONB)
    database_design: Mapped[dict | None] = mapped_column(JSONB)
    api_architecture: Mapped[dict | None] = mapped_column(JSONB)
    deployment_plan: Mapped[str | None] = mapped_column(Text)
    difficulty: Mapped[Difficulty] = mapped_column(
        SQLEnum(Difficulty, name="project_difficulty"),
        default=Difficulty.MEDIUM,
        nullable=False,
    )
    estimated_duration: Mapped[str | None] = mapped_column(String(48))  # "2 weeks"
    is_saved: Mapped[bool] = mapped_column(default=False)
