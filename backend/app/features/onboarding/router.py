"""Onboarding API — backs the Onboarding Flow screen.

`submit` stores the inputs and kicks off the analysis pipeline. By default the
pipeline runs inline via a FastAPI BackgroundTask so the slice is fully runnable
with only the API container. In production set ``USE_CELERY_ONBOARDING`` to
dispatch to the worker instead (same pipeline, different executor).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.responses import APIResponse
from app.features.auth.repository import UserRepository
from app.features.onboarding.pipeline import run_pipeline
from app.features.onboarding.schemas import OnboardingStatusOut, OnboardingSubmitRequest
from app.features.onboarding.service import OnboardingService
from app.models.enums import OnboardingStatus
from app.models.user import User

router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


async def _user(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    return await UserRepository(db).get_with_profile(user.id) or user


@router.post("/submit", response_model=APIResponse[OnboardingStatusOut])
async def submit_onboarding(
    payload: OnboardingSubmitRequest,
    background: BackgroundTasks,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(_user)],
):
    await OnboardingService(db).submit(user, payload)
    # Fire the analysis pipeline after the response is returned.
    background.add_task(run_pipeline, user.id)
    return APIResponse(
        data=OnboardingStatusOut(
            status=OnboardingStatus.ANALYZING,
            target_role=payload.target_role,
            analysis_ready=False,
        )
    )


@router.get("/status", response_model=APIResponse[OnboardingStatusOut])
async def onboarding_status(user: Annotated[User, Depends(_user)]):
    ready = user.onboarding_status == OnboardingStatus.COMPLETED
    return APIResponse(
        data=OnboardingStatusOut(
            status=user.onboarding_status,
            target_role=user.profile.target_role if user.profile else None,
            analysis_ready=ready,
        )
    )


@router.post("/run-now", response_model=APIResponse[dict])
async def run_now(user: Annotated[User, Depends(get_current_user)]):
    """Synchronously run the pipeline (useful for demos / tests)."""
    result = await run_pipeline(user.id)
    return APIResponse(data=result)
