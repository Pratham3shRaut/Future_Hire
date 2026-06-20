"""GitHub REST API client — fetches *real* public profile + repo data.

Works unauthenticated (60 req/hr); set GITHUB_API_TOKEN for higher limits.
All metrics returned here come straight from GitHub — nothing is fabricated.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

import httpx

from app.core.config import settings
from app.core.exceptions import ExternalServiceError, NotFoundError

_API = "https://api.github.com"


@dataclass(slots=True)
class GitHubData:
    username: str
    profile_url: str
    public_repos: int
    followers: int
    following: int
    total_stars: int
    top_languages: list[dict] = field(default_factory=list)  # [{name, pct}]
    pinned_without_readme: int = 0


def _headers() -> dict[str, str]:
    h = {"Accept": "application/vnd.github+json"}
    if settings.GITHUB_API_TOKEN:
        h["Authorization"] = f"Bearer {settings.GITHUB_API_TOKEN}"
    return h


async def fetch_profile(username: str) -> GitHubData:
    async with httpx.AsyncClient(timeout=15, headers=_headers()) as client:
        try:
            user_resp = await client.get(f"{_API}/users/{username}")
            if user_resp.status_code == 404:
                raise NotFoundError(f"GitHub user '{username}' not found.")
            user_resp.raise_for_status()
            user = user_resp.json()

            repos: list[dict] = []
            page = 1
            while page <= 3:  # up to 300 repos
                r = await client.get(
                    f"{_API}/users/{username}/repos",
                    params={"per_page": 100, "page": page, "sort": "updated"},
                )
                r.raise_for_status()
                batch = r.json()
                repos.extend(batch)
                if len(batch) < 100:
                    break
                page += 1
        except NotFoundError:
            raise
        except httpx.HTTPError as exc:
            raise ExternalServiceError(f"GitHub API request failed: {exc}") from exc

    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    lang_counts: Counter[str] = Counter(r["language"] for r in repos if r.get("language"))
    total_lang = sum(lang_counts.values()) or 1
    top_languages = [
        {"name": name, "pct": round(count / total_lang * 100)}
        for name, count in lang_counts.most_common(5)
    ]

    return GitHubData(
        username=username,
        profile_url=user.get("html_url", f"https://github.com/{username}"),
        public_repos=user.get("public_repos", 0),
        followers=user.get("followers", 0),
        following=user.get("following", 0),
        total_stars=total_stars,
        top_languages=top_languages,
    )
