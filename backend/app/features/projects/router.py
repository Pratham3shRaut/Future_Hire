"""AI Project Generator API — backs the Projects screen."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.responses import APIResponse
from app.features.auth.repository import UserRepository
from app.features.projects.schemas import GenerateProjectsRequest, ProjectOut
from app.features.projects.service import ProjectService
from app.models.interview import ProjectRecommendation
from app.models.user import User

router = APIRouter(prefix="/projects", tags=["AI Project Generator"])


def _out(p: ProjectRecommendation) -> ProjectOut:
    return ProjectOut(
        id=p.id,
        title=p.title,
        problem_statement=p.problem_statement,
        impact=p.impact,
        features=p.features or [],
        tech_stack=p.tech_stack or [],
        deployment_plan=p.deployment_plan,
        difficulty=p.difficulty,
        estimated_duration=p.estimated_duration,
        is_saved=p.is_saved,
    )


@router.get("", response_model=APIResponse[list[ProjectOut]])
async def list_projects(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    projects = await ProjectService(db).list_for_user(user.id)
    return APIResponse(data=[_out(p) for p in projects])


@router.post("/generate", response_model=APIResponse[list[ProjectOut]])
async def generate_projects(
    payload: GenerateProjectsRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    full = await UserRepository(db).get_with_profile(user.id) or user
    projects = await ProjectService(db).generate(full, payload.count, payload.difficulty)
    return APIResponse(data=[_out(p) for p in projects])
