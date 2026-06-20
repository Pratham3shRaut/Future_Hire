"""Job Readiness API — backs the Job Readiness Score screen."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.exceptions import NotFoundError
from app.core.responses import APIResponse
from app.features.readiness.schemas import (
    FactorBreakdown,
    ReadinessOut,
    ReadinessTrendPoint,
)
from app.features.readiness.service import JobReadinessService
from app.models.career import JobReadinessScore

router = APIRouter(prefix="/readiness", tags=["Job Readiness"])


def _out(r: JobReadinessScore) -> ReadinessOut:
    return ReadinessOut(
        score=round(r.score),
        delta=round(r.delta),
        level=r.level,
        days_to_target=r.days_to_target,
        top_percentile=r.top_percentile,
        factors=FactorBreakdown(
            resume_quality=r.resume_quality,
            projects=r.projects_score,
            github_activity=r.github_activity,
            skills=r.skills_score,
            roadmap_completion=r.roadmap_completion,
            interview_performance=r.interview_performance,
            application_activity=r.application_activity,
            communication=r.communication_score,
        ),
    )


@router.get("", response_model=APIResponse[ReadinessOut])
async def get_readiness(user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    latest = await JobReadinessService(db).latest(user.id)
    if not latest:
        raise NotFoundError("Readiness score not computed yet.")
    return APIResponse(data=_out(latest))


@router.post("/recompute", response_model=APIResponse[ReadinessOut])
async def recompute(user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    row = await JobReadinessService(db).compute(user.id)
    return APIResponse(data=_out(row))


@router.get("/trend", response_model=APIResponse[list[ReadinessTrendPoint]])
async def trend(user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    rows = await JobReadinessService(db).trend(user.id)
    return APIResponse(data=[ReadinessTrendPoint(date=r.created_at, score=r.score) for r in rows])
