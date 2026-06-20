"""GitHub Intelligence service — stores the real profile + a scored snapshot.

Health / maturity scores are *derived from real GitHub metrics* (repos, stars,
followers, language breadth). Recommendations are conditional on the actual
data. Nothing is fabricated.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.features.github.client import GitHubData, fetch_profile
from app.models.intelligence import GitHubProfile, GitHubSnapshot

logger = structlog.get_logger("github.service")


class GitHubIntelligenceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def connect(self, user_id: uuid.UUID, username: str) -> GitHubSnapshot:
        data = await fetch_profile(username.strip())

        profile = await self.session.scalar(
            select(GitHubProfile).where(
                GitHubProfile.user_id == user_id, GitHubProfile.is_deleted.is_(False)
            )
        )
        if profile is None:
            profile = GitHubProfile(
                user_id=user_id, username=data.username, profile_url=data.profile_url
            )
            self.session.add(profile)
        profile.username = data.username
        profile.profile_url = data.profile_url
        profile.public_repos = data.public_repos
        profile.followers = data.followers
        profile.following = data.following
        profile.total_stars = data.total_stars
        await self.session.flush()

        snapshot = GitHubSnapshot(
            github_profile_id=profile.id,
            user_id=user_id,
            captured_at=datetime.now(UTC),
            health_score=self._health(data),
            developer_maturity_score=self._maturity(data),
            total_commits=0,  # commit history needs the GraphQL API; left 0, not faked
            commit_streak=0,
            prs_merged=0,
            top_languages=data.top_languages,
            highlights=self._highlights(data),
            recommendations=self._recommendations(data),
        )
        self.session.add(snapshot)
        await self.session.commit()
        logger.info("github_connected", user_id=str(user_id), username=data.username)
        return snapshot

    async def latest(self, user_id: uuid.UUID) -> GitHubSnapshot:
        snap = await self.session.scalar(
            select(GitHubSnapshot)
            .where(GitHubSnapshot.user_id == user_id, GitHubSnapshot.is_deleted.is_(False))
            .order_by(GitHubSnapshot.captured_at.desc())
        )
        if not snap:
            raise NotFoundError("GitHub not connected yet.")
        return snap

    # ---- derived scoring (from real metrics only) -------------------- #
    @staticmethod
    def _health(d: GitHubData) -> float:
        score = (
            min(40, d.public_repos * 2)
            + min(30, d.total_stars)
            + min(15, d.followers)
            + min(15, len(d.top_languages) * 3)
        )
        return float(min(100, score))

    @staticmethod
    def _maturity(d: GitHubData) -> float:
        score = (
            min(50, d.total_stars * 2) + min(30, d.public_repos) + min(20, len(d.top_languages) * 4)
        )
        return float(min(100, score))

    @staticmethod
    def _highlights(d: GitHubData) -> list[str]:
        out = []
        if d.public_repos:
            out.append(f"{d.public_repos} public repositories")
        if d.total_stars:
            out.append(f"{d.total_stars} total stars earned")
        if d.top_languages:
            out.append("Primary language: " + d.top_languages[0]["name"])
        return out

    @staticmethod
    def _recommendations(d: GitHubData) -> list[str]:
        recs = []
        if d.public_repos < 3:
            recs.append("Publish more projects — aim for at least 3 polished public repos.")
        if d.total_stars == 0:
            recs.append("Share a project publicly to start earning stars and visibility.")
        if len(d.top_languages) < 2:
            recs.append("Diversify: a second language signals broader capability.")
        return recs
