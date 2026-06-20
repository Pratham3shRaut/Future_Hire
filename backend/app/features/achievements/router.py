"""Achievements API — backs the Achievements screen."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.responses import APIResponse
from app.features.achievements.service import AchievementService
from app.features.dashboard.schemas import CamelModel

router = APIRouter(prefix="/achievements", tags=["Achievements"])


class AchievementOut(CamelModel):
    code: str
    name: str
    description: str | None = None
    icon: str | None = None
    xp_reward: int
    unlocked: bool
    progress_pct: float
    unlocked_at: datetime | None = None


@router.get("", response_model=APIResponse[list[AchievementOut]])
async def list_achievements(user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    rows = await AchievementService(db).evaluate(user.id)
    out = [
        AchievementOut(
            code=ua.achievement.code,
            name=ua.achievement.name,
            description=ua.achievement.description,
            icon=ua.achievement.icon,
            xp_reward=ua.achievement.xp_reward,
            unlocked=ua.unlocked,
            progress_pct=ua.progress_pct,
            unlocked_at=ua.unlocked_at,
        )
        for ua in rows
    ]
    out.sort(key=lambda a: (not a.unlocked, -a.progress_pct))
    return APIResponse(data=out)
