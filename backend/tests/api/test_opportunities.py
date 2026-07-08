"""Integration tests for the /opportunities endpoint.

Exercises the real route (auth, profile context, fit scoring, response shape)
against the test DB via the ASGI client. The upstream job boards are patched to
a fixed set so the test is deterministic and network-free — we're testing our
aggregation/ranking, not third-party uptime.
"""

from __future__ import annotations

import pytest

from app.features.opportunities import router as opp_router
from app.features.opportunities.client import JobPosting

pytestmark = [pytest.mark.api, pytest.mark.integration]

AUTH = "/api/v1/auth"
API = "/api/v1"

_FAKE_JOBS = [
    JobPosting(
        id="remotive:1", title="Senior React Engineer", company="Acme",
        location="Worldwide", salary="$120k", url="https://remotive.com/1",
        category="Software Development", job_type="full_time",
        tags=["react", "typescript"], published_at="2026-01-01", source="Remotive",
    ),
    JobPosting(
        id="remoteok:2", title="Backend Python Developer", company="PyShop",
        location="Remote", salary=None, url="https://remoteok.com/2",
        category=None, job_type="remote", tags=["python", "django"],
        published_at="2026-01-02", source="RemoteOK",
    ),
    JobPosting(
        id="arbeitnow:3", title="COBOL Mainframe Analyst", company="OldCorp",
        location="Berlin", salary=None, url="https://arbeitnow.com/3",
        category="IT", job_type=None, tags=["cobol"], published_at=None,
        source="Arbeitnow",
    ),
]


async def _headers(client, *, target_role: str = "React Engineer") -> dict:
    await client.post(
        f"{AUTH}/register",
        json={"email": "jobs@uni.edu", "password": "Sup3rSecret!", "full_name": "Job Seeker"},
    )
    login = await client.post(
        f"{AUTH}/login", json={"email": "jobs@uni.edu", "password": "Sup3rSecret!"}
    )
    headers = {"Authorization": f"Bearer {login.json()['data']['tokens']['accessToken']}"}
    await client.post(
        f"{API}/onboarding/submit", headers=headers, json={"target_role": target_role}
    )
    return headers


@pytest.fixture(autouse=True)
def _patch_sources(monkeypatch):
    async def fake_fetch(search: str, limit: int = 24):
        return _FAKE_JOBS[:limit]

    monkeypatch.setattr(opp_router, "fetch_jobs", fake_fetch)


async def test_opportunities_returns_aggregated_jobs_with_source(client):
    headers = await _headers(client)
    resp = await client.get(f"{API}/opportunities", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]

    assert len(data) == 3
    assert {j["source"] for j in data} == {"Remotive", "RemoteOK", "Arbeitnow"}
    # Every item carries a real, clickable posting URL.
    assert all(j["url"].startswith("http") for j in data)


async def test_opportunities_ranked_by_fit_for_target_role(client):
    headers = await _headers(client, target_role="React Engineer")
    resp = await client.get(f"{API}/opportunities", headers=headers)
    data = resp.json()["data"]

    # Results are sorted by fit desc; the React role must outrank the COBOL one.
    fits = {j["title"]: j["fitScore"] for j in data}
    assert fits["Senior React Engineer"] >= fits["COBOL Mainframe Analyst"]
    assert data[0]["title"] == "Senior React Engineer"


async def test_opportunities_respects_limit(client):
    headers = await _headers(client)
    resp = await client.get(f"{API}/opportunities?limit=1", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()["data"]) == 1


async def test_opportunities_requires_auth(client):
    resp = await client.get(f"{API}/opportunities")
    assert resp.status_code in (401, 403)
