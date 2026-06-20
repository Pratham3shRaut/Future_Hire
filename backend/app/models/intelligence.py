"""Source-intelligence modules: Resume, GitHub, LinkedIn.

These store the raw artefacts + the AI/heuristic analysis derived from them.
They feed the Career GPS, Job Readiness, and Skill Gap engines.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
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
from app.models.enums import AnalysisStatus, ResumeFileType

if TYPE_CHECKING:
    pass


# --------------------------------------------------------------------------- #
# Resume Intelligence
# --------------------------------------------------------------------------- #
class ResumeUpload(AppModel):
    """A single uploaded resume file (versioned per user)."""

    __tablename__ = "resume_uploads"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[ResumeFileType] = mapped_column(
        SQLEnum(ResumeFileType, name="resume_file_type"), nullable=False
    )
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    s3_key: Mapped[str] = mapped_column(String(512), nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    parsed_data: Mapped[dict | None] = mapped_column(JSONB)  # structured parse

    analyses: Mapped[list[ResumeAnalysis]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )


class ResumeAnalysis(AppModel):
    """ATS scoring + keyword/skill gap output for one resume version."""

    __tablename__ = "resume_analyses"

    resume_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("resume_uploads.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[AnalysisStatus] = mapped_column(
        SQLEnum(AnalysisStatus, name="analysis_status"),
        default=AnalysisStatus.PENDING,
        nullable=False,
    )
    ats_score: Mapped[float | None] = mapped_column(Float)  # 0-100
    keyword_score: Mapped[float | None] = mapped_column(Float)
    impact_score: Mapped[float | None] = mapped_column(Float)
    formatting_score: Mapped[float | None] = mapped_column(Float)
    matched_keywords: Mapped[list | None] = mapped_column(JSONB)
    missing_keywords: Mapped[list | None] = mapped_column(JSONB)  # e.g. ["Docker","GraphQL"]
    recommendations: Mapped[list | None] = mapped_column(JSONB)
    raw_ai_response: Mapped[dict | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(Text)

    resume: Mapped[ResumeUpload] = relationship(back_populates="analyses")


# --------------------------------------------------------------------------- #
# GitHub Intelligence
# --------------------------------------------------------------------------- #
class GitHubProfile(AppModel):
    __tablename__ = "github_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    username: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    profile_url: Mapped[str] = mapped_column(String(512), nullable=False)
    public_repos: Mapped[int] = mapped_column(Integer, default=0)
    followers: Mapped[int] = mapped_column(Integer, default=0)
    following: Mapped[int] = mapped_column(Integer, default=0)
    total_stars: Mapped[int] = mapped_column(Integer, default=0)
    access_token: Mapped[str | None] = mapped_column(String(255))  # encrypted at rest

    snapshots: Mapped[list[GitHubSnapshot]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )


class GitHubSnapshot(AppModel):
    """Point-in-time analysis of a GitHub profile — enables trend tracking."""

    __tablename__ = "github_snapshots"

    github_profile_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("github_profiles.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    health_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    developer_maturity_score: Mapped[float] = mapped_column(Float, default=0.0)
    total_commits: Mapped[int] = mapped_column(Integer, default=0)
    commit_streak: Mapped[int] = mapped_column(Integer, default=0)
    prs_merged: Mapped[int] = mapped_column(Integer, default=0)
    top_languages: Mapped[list | None] = mapped_column(JSONB)  # [{name, pct}]
    contribution_calendar: Mapped[dict | None] = mapped_column(JSONB)
    highlights: Mapped[list | None] = mapped_column(JSONB)
    recommendations: Mapped[list | None] = mapped_column(JSONB)

    profile: Mapped[GitHubProfile] = relationship(back_populates="snapshots")


# --------------------------------------------------------------------------- #
# LinkedIn Intelligence
# --------------------------------------------------------------------------- #
class LinkedInProfile(AppModel):
    __tablename__ = "linkedin_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    profile_url: Mapped[str] = mapped_column(String(512), nullable=False)
    headline: Mapped[str | None] = mapped_column(String(512))
    summary: Mapped[str | None] = mapped_column(Text)
    raw_experience: Mapped[list | None] = mapped_column(JSONB)
    raw_skills: Mapped[list | None] = mapped_column(JSONB)
    connections: Mapped[int] = mapped_column(Integer, default=0)

    # Derived scores
    linkedin_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    networking_score: Mapped[float] = mapped_column(Float, default=0.0)
    optimization_suggestions: Mapped[list | None] = mapped_column(JSONB)
