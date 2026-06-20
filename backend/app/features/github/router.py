"""GitHub Intelligence API — backs the GitHub Intel screen (real GitHub data)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.responses import APIResponse
from app.features.dashboard.schemas import CamelModel
from app.features.github.service import GitHubIntelligenceService
from app.models.intelligence import GitHubSnapshot

router = APIRouter(prefix="/github", tags=["GitHub Intelligence"])


class ConnectGitHubRequest(CamelModel):
    username: str


class GitHubLanguage(CamelModel):
    name: str
    pct: int


class GitHubOut(CamelModel):
    score: float
    developer_maturity_score: float
    commits: int
    streak: int
    prs_merged: int
    top_languages: list[GitHubLanguage] = []
    highlights: list[str] = []
    recommendations: list[str] = []


def _out(s: GitHubSnapshot) -> GitHubOut:
    return GitHubOut(
        score=s.health_score,
        developer_maturity_score=s.developer_maturity_score,
        commits=s.total_commits,
        streak=s.commit_streak,
        prs_merged=s.prs_merged,
        top_languages=[GitHubLanguage(**lang) for lang in (s.top_languages or [])],
        highlights=s.highlights or [],
        recommendations=s.recommendations or [],
    )


@router.get("", response_model=APIResponse[GitHubOut])
async def get_github(user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    snap = await GitHubIntelligenceService(db).latest(user.id)
    return APIResponse(data=_out(snap))


@router.post("/connect", response_model=APIResponse[GitHubOut])
async def connect_github(
    payload: ConnectGitHubRequest, user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]
):
    snap = await GitHubIntelligenceService(db).connect(user.id, payload.username)
    return APIResponse(data=_out(snap))
