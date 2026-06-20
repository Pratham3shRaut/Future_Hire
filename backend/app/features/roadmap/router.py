"""Roadmap API — backs the Personalized Roadmap screen."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.responses import APIResponse
from app.features.auth.repository import UserRepository
from app.features.roadmap.schemas import RoadmapOut, TaskToggleRequest
from app.features.roadmap.service import RoadmapService, to_out
from app.models.user import User

router = APIRouter(prefix="/roadmap", tags=["Roadmap"])


async def _user(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    return await UserRepository(db).get_with_profile(user.id) or user


@router.get("", response_model=APIResponse[RoadmapOut])
async def get_roadmap(
    db: Annotated[AsyncSession, Depends(get_db)], user: Annotated[User, Depends(get_current_user)]
):
    roadmap = await RoadmapService(db).get_active(user.id)
    return APIResponse(data=to_out(roadmap))


@router.post("/generate", response_model=APIResponse[RoadmapOut])
async def generate_roadmap(
    db: Annotated[AsyncSession, Depends(get_db)], user: Annotated[User, Depends(_user)]
):
    roadmap = await RoadmapService(db).generate_initial(user)
    return APIResponse(data=to_out(roadmap))


@router.patch("/tasks/{task_id}", response_model=APIResponse[RoadmapOut])
async def toggle_task(
    task_id: uuid.UUID,
    payload: TaskToggleRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    roadmap = await RoadmapService(db).toggle_task(user.id, task_id, payload.completed)
    return APIResponse(data=to_out(roadmap))
