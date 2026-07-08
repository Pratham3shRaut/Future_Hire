"""Multi-platform live job-postings aggregator.

Pulls *real* postings from several free job boards in parallel, normalises them
to a common ``JobPosting`` shape, de-duplicates across sources, and caches the
merged result in Redis. Everything here is real data; a source that is
unavailable (network error, or, for Adzuna, no API key configured) is skipped
without failing the others.

Sources
    - Remotive   — https://remotive.com/api          (no key)
    - Arbeitnow  — https://www.arbeitnow.com/api      (no key)
    - RemoteOK   — https://remoteok.com/api           (no key)
    - Adzuna     — https://developer.adzuna.com       (free app id/key; optional)
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import asdict, dataclass

import httpx
import structlog

from app.core.config import settings
from app.core.redis import redis_client

logger = structlog.get_logger("opportunities.client")

_CACHE_TTL = 1800  # 30 min
_HTTP_TIMEOUT = 12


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
    source: str


def _clean(value: object) -> str:
    return str(value or "").strip()


# --------------------------------------------------------------------------- #
# Per-source adapters. Each takes an httpx client + search term and returns a
# list[JobPosting]; each is individually try/except-wrapped by the caller.
# --------------------------------------------------------------------------- #
async def _remotive(http: httpx.AsyncClient, search: str, limit: int) -> list[JobPosting]:
    params: dict[str, object] = {"limit": limit}
    if search:
        params["search"] = search
    resp = await http.get("https://remotive.com/api/remote-jobs", params=params)
    resp.raise_for_status()
    jobs = resp.json().get("jobs", [])
    return [
        JobPosting(
            id=f"remotive:{j.get('id')}",
            title=_clean(j.get("title")),
            company=_clean(j.get("company_name")),
            location=j.get("candidate_required_location") or None,
            salary=j.get("salary") or None,
            url=_clean(j.get("url")),
            category=j.get("category"),
            job_type=j.get("job_type"),
            tags=[t for t in (j.get("tags") or []) if t][:8],
            published_at=j.get("publication_date"),
            source="Remotive",
        )
        for j in jobs
    ]


async def _arbeitnow(http: httpx.AsyncClient, search: str, limit: int) -> list[JobPosting]:
    # Arbeitnow has no server-side search param on the free feed; we filter client-side.
    resp = await http.get("https://www.arbeitnow.com/api/job-board-api")
    resp.raise_for_status()
    data = resp.json().get("data", [])
    term = search.lower()
    out: list[JobPosting] = []
    for j in data:
        title = _clean(j.get("title"))
        tags = [t for t in (j.get("tags") or []) if t][:8]
        if term and term not in title.lower() and not any(term in t.lower() for t in tags):
            continue
        out.append(
            JobPosting(
                id=f"arbeitnow:{j.get('slug')}",
                title=title,
                company=_clean(j.get("company_name")),
                location=j.get("location") or None,
                salary=None,
                url=_clean(j.get("url")),
                category=(j.get("job_types") or [None])[0],
                job_type="remote" if j.get("remote") else None,
                tags=tags,
                published_at=None,
                source="Arbeitnow",
            )
        )
        if len(out) >= limit:
            break
    return out


async def _remoteok(http: httpx.AsyncClient, search: str, limit: int) -> list[JobPosting]:
    resp = await http.get("https://remoteok.com/api", headers={"User-Agent": "FutureHire/1.0"})
    resp.raise_for_status()
    rows = resp.json()
    term = search.lower()
    out: list[JobPosting] = []
    for j in rows:
        # The first element is a legal/notice object, not a job.
        if not isinstance(j, dict) or not j.get("id") or not j.get("position"):
            continue
        title = _clean(j.get("position"))
        tags = [t for t in (j.get("tags") or []) if t][:8]
        if term and term not in title.lower() and not any(term in t.lower() for t in tags):
            continue
        sal_min, sal_max = j.get("salary_min"), j.get("salary_max")
        salary = f"${sal_min:,} - ${sal_max:,}" if sal_min and sal_max else None
        out.append(
            JobPosting(
                id=f"remoteok:{j.get('id')}",
                title=title,
                company=_clean(j.get("company")),
                location=j.get("location") or "Remote",
                salary=salary,
                url=_clean(j.get("url")),
                category=None,
                job_type="remote",
                tags=tags,
                published_at=j.get("date"),
                source="RemoteOK",
            )
        )
        if len(out) >= limit:
            break
    return out


async def _adzuna(http: httpx.AsyncClient, search: str, limit: int) -> list[JobPosting]:
    if not (settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY):
        return []  # not configured — skip silently
    country = settings.ADZUNA_COUNTRY
    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
    params = {
        "app_id": settings.ADZUNA_APP_ID,
        "app_key": settings.ADZUNA_APP_KEY,
        "results_per_page": min(limit, 50),
        "what": search or "software engineer",
        "content-type": "application/json",
    }
    resp = await http.get(url, params=params)
    resp.raise_for_status()
    results = resp.json().get("results", [])
    out: list[JobPosting] = []
    for j in results:
        sal_min, sal_max = j.get("salary_min"), j.get("salary_max")
        salary = f"${int(sal_min):,} - ${int(sal_max):,}" if sal_min and sal_max else None
        out.append(
            JobPosting(
                id=f"adzuna:{j.get('id')}",
                title=_clean(j.get("title")),
                company=_clean((j.get("company") or {}).get("display_name")),
                location=_clean((j.get("location") or {}).get("display_name")) or None,
                salary=salary,
                url=_clean(j.get("redirect_url")),
                category=(j.get("category") or {}).get("label"),
                job_type=j.get("contract_time"),
                tags=[],
                published_at=j.get("created"),
                source="Adzuna",
            )
        )
    return out


_SOURCES = (_remotive, _arbeitnow, _remoteok, _adzuna)


def _dedupe(jobs: list[JobPosting]) -> list[JobPosting]:
    """Drop cross-source duplicates, keyed on (title, company). First wins."""
    seen: set[tuple[str, str]] = set()
    unique: list[JobPosting] = []
    for j in jobs:
        key = (j.title.lower(), j.company.lower())
        if not j.title or not j.company or key in seen:
            continue
        seen.add(key)
        unique.append(j)
    return unique


async def fetch_jobs(search: str, limit: int = 24) -> list[JobPosting]:
    search = search.strip()
    cache_key = f"jobs:agg:{search.lower()}:{limit}"
    cached = await redis_client.get(cache_key)
    if cached:
        return [JobPosting(**j) for j in json.loads(cached)]

    # Ask each source for a share of the limit; dedup trims the merged pool.
    per_source = max(8, limit)
    async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT, follow_redirects=True) as http:
        results = await asyncio.gather(
            *(src(http, search, per_source) for src in _SOURCES),
            return_exceptions=True,
        )

    merged: list[JobPosting] = []
    for src, result in zip(_SOURCES, results, strict=True):
        if isinstance(result, Exception):
            logger.warning("job_source_failed", source=src.__name__, error=str(result))
            continue
        merged.extend(result)

    jobs = _dedupe(merged)[:limit]
    if jobs:
        await redis_client.set(cache_key, json.dumps([asdict(j) for j in jobs]), ex=_CACHE_TTL)
    logger.info("jobs_aggregated", search=search, count=len(jobs), sources=len(_SOURCES))
    return jobs
