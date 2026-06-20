"""LinkedIn Intelligence API.

LinkedIn has no open API, so the user supplies their profile details. Scores are
derived from real profile completeness; AI (if configured) adds optimization
suggestions. Nothing is fabricated.
"""

from __future__ import annotations

import json
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.base import ChatMessage
from app.ai.gateway import ai_gateway
from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.exceptions import NotFoundError
from app.core.responses import APIResponse
from app.features.dashboard.schemas import CamelModel
from app.models.intelligence import LinkedInProfile

router = APIRouter(prefix="/linkedin", tags=["LinkedIn Intelligence"])


class LinkedInUpsert(CamelModel):
    profile_url: str
    headline: str | None = None
    summary: str | None = None
    skills: list[str] = []
    connections: int = 0


class LinkedInOut(CamelModel):
    profile_url: str
    headline: str | None = None
    linkedin_score: float
    networking_score: float
    optimization_suggestions: list[str] = []
    skills: list[str] = []


def _out(p: LinkedInProfile) -> LinkedInOut:
    return LinkedInOut(
        profile_url=p.profile_url,
        headline=p.headline,
        linkedin_score=p.linkedin_score,
        networking_score=p.networking_score,
        optimization_suggestions=p.optimization_suggestions or [],
        skills=p.raw_skills or [],
    )


def _completeness_score(p: LinkedInUpsert) -> float:
    score = 0.0
    if p.headline:
        score += 25
    if p.summary and len(p.summary) > 120:
        score += 25
    score += min(30, len(p.skills) * 3)
    score += min(20, p.connections / 50)
    return round(min(100.0, score), 1)


def _networking_score(connections: int) -> float:
    return round(min(100.0, connections / 5), 1)


def _suggestions(p: LinkedInUpsert) -> list[str]:
    out = []
    if not p.headline:
        out.append("Add a specific, role-targeted headline.")
    if not p.summary or len(p.summary) <= 120:
        out.append("Write a 2-3 sentence summary highlighting impact.")
    if len(p.skills) < 5:
        out.append("List at least 5 relevant skills for recruiter search.")
    if p.connections < 100:
        out.append("Grow your network — aim for 100+ relevant connections.")
    return out


@router.get("", response_model=APIResponse[LinkedInOut])
async def get_linkedin(user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    p = await db.scalar(
        select(LinkedInProfile).where(
            LinkedInProfile.user_id == user.id, LinkedInProfile.is_deleted.is_(False)
        )
    )
    if not p:
        raise NotFoundError("LinkedIn profile not added yet.")
    return APIResponse(data=_out(p))


@router.put("", response_model=APIResponse[LinkedInOut])
async def upsert_linkedin(
    payload: LinkedInUpsert, user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]
):
    p = await db.scalar(
        select(LinkedInProfile).where(
            LinkedInProfile.user_id == user.id, LinkedInProfile.is_deleted.is_(False)
        )
    )
    if p is None:
        p = LinkedInProfile(user_id=user.id, profile_url=payload.profile_url)
        db.add(p)
    p.profile_url = payload.profile_url
    p.headline = payload.headline
    p.summary = payload.summary
    p.raw_skills = payload.skills
    p.connections = payload.connections
    p.linkedin_score = _completeness_score(payload)
    p.networking_score = _networking_score(payload.connections)

    suggestions = _suggestions(payload)
    if ai_gateway.providers and payload.headline:
        try:
            result = await ai_gateway.complete(
                messages=[
                    ChatMessage(
                        "user",
                        f"Suggest 3 concise LinkedIn improvements as a JSON array of "
                        f"strings for headline: '{payload.headline}', "
                        f"summary: '{(payload.summary or '')[:500]}'.",
                    )
                ],
                feature="linkedin_optimize",
                user_id=user.id,
                json_mode=True,
                max_tokens=300,
            )
            content = result.content.strip()
            ai_suggestions = json.loads(content) if content.startswith("[") else None
            if isinstance(ai_suggestions, list) and ai_suggestions:
                suggestions = [str(s) for s in ai_suggestions][:5]
        except Exception:
            pass
    p.optimization_suggestions = suggestions

    await db.commit()
    return APIResponse(data=_out(p))
