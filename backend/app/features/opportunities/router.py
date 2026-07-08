"""Hidden Opportunities API — surfaces real, live job postings matched to the
user's target role, with a derived fit score. Free upstream (Remotive), no key.

"Add to tracker" is handled by the existing ``POST /applications`` endpoint from
the frontend, so saved jobs flow straight into the Kanban board.
"""

from __future__ import annotations

import re
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.responses import APIResponse
from app.features.auth.repository import UserRepository
from app.features.dashboard.schemas import CamelModel
from app.features.opportunities.client import JobPosting, fetch_jobs
from app.models.user import User
from app.shared.profile_context import build_profile_context

router = APIRouter(prefix="/opportunities", tags=["Hidden Opportunities"])

_WORD_RE = re.compile(r"[a-z0-9+#.]+")


class OpportunityOut(CamelModel):
    id: str
    title: str
    company: str
    location: str | None = None
    salary: str | None = None
    url: str
    category: str | None = None
    job_type: str | None = None
    tags: list[str] = []
    published_at: str | None = None
    fit_score: int | None = None
    source: str


def _tokens(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.lower()))


def _fit(job: JobPosting, profile_tokens: set[str]) -> int | None:
    if not profile_tokens:
        return None
    job_tokens = _tokens(job.title) | {t.lower() for t in job.tags}
    overlap = len(profile_tokens & job_tokens)
    return min(99, 45 + overlap * 12)


@router.get("", response_model=APIResponse[list[OpportunityOut]])
async def list_opportunities(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    search: str | None = Query(None, description="Defaults to your target role"),
    limit: int = Query(24, ge=1, le=50),
):
    full = await UserRepository(db).get_with_profile(user.id) or user
    ctx = await build_profile_context(db, full)
    query = (search or ctx.target_role or "software engineer").strip()

    profile_tokens = _tokens(ctx.target_role) | {s.lower() for s in ctx.skills}
    jobs = await fetch_jobs(query, limit=limit)
    items = [
        OpportunityOut(
            id=j.id,
            title=j.title,
            company=j.company,
            location=j.location,
            salary=j.salary,
            url=j.url,
            category=j.category,
            job_type=j.job_type,
            tags=j.tags,
            published_at=j.published_at,
            fit_score=_fit(j, profile_tokens),
            source=j.source,
        )
        for j in jobs
    ]
    items.sort(key=lambda o: o.fit_score or 0, reverse=True)
    return APIResponse(data=items)
