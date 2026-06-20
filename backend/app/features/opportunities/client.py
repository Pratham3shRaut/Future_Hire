"""Live job-postings client.

Pulls *real* postings from the Remotive public API — free, no API key required
(https://remotive.com/api). Results are cached in Redis briefly to respect their
rate guidance. Nothing here is fabricated; if the upstream is unavailable we
return an empty list and let the UI show an empty state.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

import httpx
import structlog

from app.core.redis import redis_client

logger = structlog.get_logger("opportunities.client")

_REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
_CACHE_TTL = 1800  # 30 min


@dataclass(slots=True)
class JobPosting:
    id: str
    title: str
    company: str
    location: str | None
    salary: str | None
    url: str
    category: str | None
    job_type: str | None
    tags: list[str]
    published_at: str | None


async def fetch_jobs(search: str, limit: int = 24) -> list[JobPosting]:
    cache_key = f"jobs:remotive:{search.lower().strip()}:{limit}"
    cached = await redis_client.get(cache_key)
    if cached:
        return [JobPosting(**j) for j in json.loads(cached)]

    params = {"limit": limit}
    if search.strip():
        params["search"] = search.strip()

    try:
        async with httpx.AsyncClient(timeout=12) as client:
            resp = await client.get(_REMOTIVE_URL, params=params)
            resp.raise_for_status()
            payload = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("remotive_fetch_failed", error=str(exc))
        return []

    jobs = [
        JobPosting(
            id=str(j.get("id")),
            title=j.get("title", "").strip(),
            company=j.get("company_name", "").strip(),
            location=(j.get("candidate_required_location") or None),
            salary=(j.get("salary") or None),
            url=j.get("url", ""),
            category=j.get("category"),
            job_type=j.get("job_type"),
            tags=[t for t in (j.get("tags") or []) if t][:8],
            published_at=j.get("publication_date"),
        )
        for j in payload.get("jobs", [])
    ]
    await redis_client.set(cache_key, json.dumps([asdict(j) for j in jobs]), ex=_CACHE_TTL)
    return jobs
