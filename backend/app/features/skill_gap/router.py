"""Skill Gap API — backs the Skill Gap Analysis screen (radar charts)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.responses import APIResponse
from app.features.auth.repository import UserRepository
from app.features.skill_gap.schemas import SkillGapOut
from app.features.skill_gap.service import SkillGapService, to_out
from app.models.user import User

router = APIRouter(prefix="/skill-gap", tags=["Skill Gap Analysis"])


async def _user(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    return await UserRepository(db).get_with_profile(user.id) or user


@router.get("", response_model=APIResponse[SkillGapOut])
async def get_skill_gap(
    db: Annotated[AsyncSession, Depends(get_db)], user: Annotated[User, Depends(get_current_user)]
):
    analysis = await SkillGapService(db).latest(user.id)
    return APIResponse(data=to_out(analysis))


@router.post("/generate", response_model=APIResponse[SkillGapOut])
async def generate_skill_gap(
    db: Annotated[AsyncSession, Depends(get_db)], user: Annotated[User, Depends(_user)]
):
    analysis = await SkillGapService(db).generate(user)
    return APIResponse(data=to_out(analysis))
