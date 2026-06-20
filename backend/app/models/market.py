"""Market Intelligence + Placement Heatmap (peer benchmarking)."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import (
    Date,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy import (
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import AppModel
from app.models.enums import SkillCategory


class MarketTrend(AppModel):
    """Trending skill/framework demand snapshot (chart-ready)."""

    __tablename__ = "market_trends"

    skill_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    category: Mapped[SkillCategory] = mapped_column(
        SQLEnum(SkillCategory, name="market_skill_category"),
        default=SkillCategory.OTHER,
        nullable=False,
    )
    demand: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    growth_pct: Mapped[float] = mapped_column(Float, default=0.0)  # e.g. +41
    region: Mapped[str] = mapped_column(String(64), default="global", index=True)
    captured_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)


class SalaryTrend(AppModel):
    """Monthly salary band by seniority for a role/region (chart-ready)."""

    __tablename__ = "salary_trends"

    role: Mapped[str] = mapped_column(String(160), index=True, nullable=False)
    region: Mapped[str] = mapped_column(String(64), default="india", index=True)
    month_label: Mapped[str] = mapped_column(String(16), nullable=False)  # "Jun"
    captured_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    entry: Mapped[float] = mapped_column(Float, default=0.0)  # LPA
    mid: Mapped[float] = mapped_column(Float, default=0.0)
    senior: Mapped[float] = mapped_column(Float, default=0.0)


class PlacementHeatmap(AppModel):
    """Per-user peer benchmarking row — ranks/percentiles per skill category."""

    __tablename__ = "placement_heatmaps"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    cohort: Mapped[str | None] = mapped_column(String(120))  # university / batch / role
    overall_percentile: Mapped[float] = mapped_column(Float, default=0.0)
    placement_readiness: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    category_ranking: Mapped[int | None] = mapped_column(Integer)
    cohort_size: Mapped[int | None] = mapped_column(Integer)
    # [{category, you, peers, percentile}] consumed by the heatmap viz
    skill_rankings: Mapped[list | None] = mapped_column(JSONB)
