"""Roadmap engine, Weekly Missions, and gamified Achievements."""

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
    UniqueConstraint,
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
    MissionStatus,
    Priority,
    RoadmapHorizon,
    TaskStatus,
)

if TYPE_CHECKING:
    pass


class Roadmap(AppModel):
    """A generated plan (30/60/90-day) composed of weekly buckets of tasks."""

    __tablename__ = "roadmaps"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    horizon: Mapped[RoadmapHorizon] = mapped_column(
        SQLEnum(RoadmapHorizon, name="roadmap_horizon"),
        default=RoadmapHorizon.NINETY_DAY,
        nullable=False,
    )
    target_role: Mapped[str | None] = mapped_column(String(160))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    progress_pct: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_outcome: Mapped[str | None] = mapped_column(Text)

    tasks: Mapped[list[RoadmapTask]] = relationship(
        back_populates="roadmap", cascade="all, delete-orphan", order_by="RoadmapTask.order_index"
    )


class RoadmapTask(AppModel):
    __tablename__ = "roadmap_tasks"

    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("roadmaps.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    week_number: Mapped[int] = mapped_column(Integer, default=1, index=True)
    week_title: Mapped[str | None] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    duration: Mapped[str | None] = mapped_column(String(32))  # e.g. "4h"
    priority: Mapped[Priority] = mapped_column(
        SQLEnum(Priority, name="task_priority"), default=Priority.MED, nullable=False
    )
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(TaskStatus, name="task_status"), default=TaskStatus.UPCOMING, nullable=False
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    roadmap: Mapped[Roadmap] = relationship(back_populates="tasks")


class WeeklyMission(AppModel):
    """Auto-generated weekly mission with XP reward."""

    __tablename__ = "weekly_missions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(64))  # project|dsa|resume|apply
    difficulty: Mapped[Difficulty] = mapped_column(
        SQLEnum(Difficulty, name="mission_difficulty"),
        default=Difficulty.MEDIUM,
        nullable=False,
    )
    xp_reward: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    points: Mapped[int] = mapped_column(Integer, default=0)
    badge: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[MissionStatus] = mapped_column(
        SQLEnum(MissionStatus, name="mission_status"),
        default=MissionStatus.ACTIVE,
        nullable=False,
    )
    week_starting: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    progress: Mapped[MissionProgress | None] = relationship(
        back_populates="mission", uselist=False, cascade="all, delete-orphan"
    )


class MissionProgress(AppModel):
    __tablename__ = "mission_progress"
    __table_args__ = (UniqueConstraint("mission_id"),)

    mission_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("weekly_missions.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    progress_pct: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    current_value: Mapped[int] = mapped_column(Integer, default=0)
    target_value: Mapped[int] = mapped_column(Integer, default=1)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    mission: Mapped[WeeklyMission] = relationship(back_populates="progress")


class Achievement(AppModel):
    """Catalog of unlockable achievements (badges)."""

    __tablename__ = "achievements"

    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    icon: Mapped[str | None] = mapped_column(String(64))
    xp_reward: Mapped[int] = mapped_column(Integer, default=0)
    # Machine-readable unlock rule, e.g. {"metric":"applications","gte":50}
    criteria: Mapped[dict | None] = mapped_column(JSONB)

    user_achievements: Mapped[list[UserAchievement]] = relationship(back_populates="achievement")


class UserAchievement(AppModel):
    __tablename__ = "user_achievements"
    __table_args__ = (UniqueConstraint("user_id", "achievement_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    achievement_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("achievements.id", ondelete="CASCADE"), index=True
    )
    unlocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    unlocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    progress_pct: Mapped[float] = mapped_column(Float, default=0.0)

    achievement: Mapped[Achievement] = relationship(back_populates="user_achievements")
