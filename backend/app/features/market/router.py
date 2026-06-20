"""Market Intelligence API.

Market data is global (not user-specific). It is AI-generated for the user's
target role and cached in the DB for the day. With no AI key, it returns empty
(the UI shows an empty state) — no hardcoded trend numbers.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import ai_gateway
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.responses import APIResponse
from app.features.auth.repository import UserRepository
from app.features.dashboard.schemas import CamelModel
from app.models.enums import SkillCategory
from app.models.market import MarketTrend, SalaryTrend
from app.models.user import User

logger = structlog.get_logger("market.service")
router = APIRouter(prefix="/market", tags=["Market Intelligence"])


class TrendingSkill(CamelModel):
    name: str
    demand: float
    growth: str


class SalaryPoint(CamelModel):
    month: str
    entry: float
    mid: float
    senior: float


class MarketOut(CamelModel):
    role: str
    region: str
    trending_skills: list[TrendingSkill] = []
    salary_trend: list[SalaryPoint] = []
    insights: list[str] = []
    generated: bool = False


def _target_role(user: User) -> str:
    return (user.profile.target_role if user.profile else None) or "Software Engineer"


@router.get("", response_model=APIResponse[MarketOut])
async def get_market(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    region: str = "india",
):
    full = await UserRepository(db).get_with_profile(user.id) or user
    role = _target_role(full)
    today = date.today()

    trends = (
        (
            await db.execute(
                select(MarketTrend).where(
                    MarketTrend.region == region,
                    MarketTrend.captured_on == today,
                    MarketTrend.is_deleted.is_(False),
                )
            )
        )
        .scalars()
        .all()
    )
    salaries = (
        (
            await db.execute(
                select(SalaryTrend)
                .where(
                    SalaryTrend.role == role,
                    SalaryTrend.region == region,
                    SalaryTrend.captured_on == today,
                    SalaryTrend.is_deleted.is_(False),
                )
                .order_by(SalaryTrend.created_at)
            )
        )
        .scalars()
        .all()
    )

    generated = False
    insights: list[str] = []
    if not trends and not salaries and ai_gateway.providers:
        trends, salaries, insights = await _generate(db, role, region, today, user.id)
        generated = True

    return APIResponse(
        data=MarketOut(
            role=role,
            region=region,
            trending_skills=[
                TrendingSkill(name=t.skill_name, demand=t.demand, growth=f"{t.growth_pct:+.0f}%")
                for t in trends
            ],
            salary_trend=[
                SalaryPoint(month=s.month_label, entry=s.entry, mid=s.mid, senior=s.senior)
                for s in salaries
            ],
            insights=insights,
            generated=generated,
        )
    )


async def _generate(db: AsyncSession, role: str, region: str, today: date, user_id):
    result = await ai_gateway.complete_template(
        "market_intelligence",
        feature="market_intelligence",
        user_id=user_id,
        target_role=role,
        region=region,
    )
    d = result.json()
    trends, salaries = [], []
    for item in d.get("trending_skills", []):
        growth_raw = str(item.get("growth", "0")).strip().rstrip("%").replace("+", "")
        try:
            growth = float(growth_raw)
        except ValueError:
            growth = 0.0
        t = MarketTrend(
            skill_name=item.get("name", "?"),
            category=SkillCategory.OTHER,
            demand=float(item.get("demand", 0)),
            growth_pct=growth,
            region=region,
            captured_on=today,
        )
        db.add(t)
        trends.append(t)
    for item in d.get("salary_trend", []):
        s = SalaryTrend(
            role=role,
            region=region,
            month_label=item.get("month", ""),
            captured_on=today,
            entry=float(item.get("entry", 0)),
            mid=float(item.get("mid", 0)),
            senior=float(item.get("senior", 0)),
        )
        db.add(s)
        salaries.append(s)
    await db.commit()
    logger.info("market_generated", role=role, region=region)
    return trends, salaries, d.get("insights", [])
