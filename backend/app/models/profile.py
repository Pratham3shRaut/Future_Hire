"""Profile sub-entities: Skills (catalog + per-user), Education, Experience,
Projects, Certifications.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy import (
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AppModel
from app.models.enums import ProficiencyLevel, SkillCategory

if TYPE_CHECKING:
    from app.models.user import User


class Skill(AppModel):
    """Global skill catalog (shared taxonomy used by gap analysis & market)."""

    __tablename__ = "skills"

    name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[SkillCategory] = mapped_column(
        SQLEnum(SkillCategory, name="skill_category"),
        default=SkillCategory.OTHER,
        nullable=False,
        index=True,
    )
    description: Mapped[str | None] = mapped_column(Text)
    # Market signal (kept fresh by the market-intelligence worker)
    market_demand: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    learning_difficulty: Mapped[int] = mapped_column(Integer, default=3)  # 1-5

    user_skills: Mapped[list[UserSkill]] = relationship(back_populates="skill")


class UserSkill(AppModel):
    """A skill the user possesses, with self/AI-assessed proficiency."""

    __tablename__ = "user_skills"
    __table_args__ = (UniqueConstraint("user_id", "skill_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), index=True
    )
    proficiency: Mapped[ProficiencyLevel] = mapped_column(
        SQLEnum(ProficiencyLevel, name="proficiency_level"),
        default=ProficiencyLevel.BEGINNER,
        nullable=False,
    )
    score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100 normalized
    source: Mapped[str] = mapped_column(String(32), default="self")  # self|resume|github|ai
    evidence: Mapped[dict | None] = mapped_column(JSONB)

    user: Mapped[User] = relationship(back_populates="skills")
    skill: Mapped[Skill] = relationship(back_populates="user_skills")


class Education(AppModel):
    __tablename__ = "education"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    institution: Mapped[str] = mapped_column(String(255), nullable=False)
    degree: Mapped[str | None] = mapped_column(String(160))
    field_of_study: Mapped[str | None] = mapped_column(String(160))
    grade: Mapped[str | None] = mapped_column(String(32))
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="education")


class Experience(AppModel):
    __tablename__ = "experience"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    employment_type: Mapped[str | None] = mapped_column(String(48))  # internship|full_time
    location: Mapped[str | None] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text)
    highlights: Mapped[list | None] = mapped_column(JSONB)
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="experience")


class Project(AppModel):
    __tablename__ = "projects"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    tech_stack: Mapped[list | None] = mapped_column(JSONB)
    repo_url: Mapped[str | None] = mapped_column(String(512))
    live_url: Mapped[str | None] = mapped_column(String(512))
    highlights: Mapped[list | None] = mapped_column(JSONB)
    quality_score: Mapped[float | None] = mapped_column(Float)  # AI-rated 0-100

    user: Mapped[User] = relationship(back_populates="projects")


class Certification(AppModel):
    __tablename__ = "certifications"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    issuer: Mapped[str | None] = mapped_column(String(160))
    credential_id: Mapped[str | None] = mapped_column(String(160))
    credential_url: Mapped[str | None] = mapped_column(String(512))
    issued_date: Mapped[date | None] = mapped_column(Date)
    expiry_date: Mapped[date | None] = mapped_column(Date)

    user: Mapped[User] = relationship(back_populates="certifications")
