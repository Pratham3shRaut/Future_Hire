"""Dashboard API — one call powers the whole main dashboard screen."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.responses import APIResponse
from app.features.auth.repository import UserRepository
from app.features.dashboard.pipeline import refresh_dashboard
from app.features.dashboard.schemas import DashboardResponse
from app.features.dashboard.service import DashboardService
from app.models.user import User

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


async def _user_with_profile(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    # Ensure profile/subscription are eager-loaded for the widgets.
    full = await UserRepository(db).get_with_profile(user.id)
    return full or user


@router.get("", response_model=APIResponse[DashboardResponse])
async def get_dashboard(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(_user_with_profile)],
):
    data = await DashboardService(db).get_dashboard(user)
    return APIResponse(data=data)


@router.post("/refresh", response_model=APIResponse[DashboardResponse])
async def refresh_and_get_dashboard(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(_user_with_profile)],
):
    """Recompute the engines (Skill Gap / Career GPS / Readiness) and return the
    freshly aggregated dashboard. Backs the "Run analysis" action on the UI."""
    await refresh_dashboard(db, user.id)
    refreshed = await UserRepository(db).get_with_profile(user.id) or user
    data = await DashboardService(db).get_dashboard(refreshed)
    return APIResponse(data=data)
