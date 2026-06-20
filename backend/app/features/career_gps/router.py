"""Career GPS API — backs the Career GPS screen."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.responses import APIResponse
from app.features.auth.repository import UserRepository
from app.features.career_gps.schemas import CareerGPSOut
from app.features.career_gps.service import CareerGPSService, gps_to_out
from app.models.user import User

router = APIRouter(prefix="/career-gps", tags=["Career GPS"])


async def _user(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    return await UserRepository(db).get_with_profile(user.id) or user


@router.get("", response_model=APIResponse[CareerGPSOut])
async def get_gps(
    db: Annotated[AsyncSession, Depends(get_db)], user: Annotated[User, Depends(_user)]
):
    gps = await CareerGPSService(db).get(user.id)
    return APIResponse(data=gps_to_out(gps))


@router.post("/generate", response_model=APIResponse[CareerGPSOut])
async def generate_gps(
    db: Annotated[AsyncSession, Depends(get_db)], user: Annotated[User, Depends(_user)]
):
    gps = await CareerGPSService(db).generate(user)
    return APIResponse(data=gps_to_out(gps))
