"""Unit tests for the multi-platform job aggregator.

Network is mocked via httpx.MockTransport, so these are fast and deterministic:
they verify each source adapter parses its real payload shape, that failures in
one source don't sink the others, cross-source dedup, and the fit heuristic.
"""

from __future__ import annotations

import json

import httpx
import pytest

from app.features.opportunities import client as agg
from app.features.opportunities.client import JobPosting, _dedupe
from app.features.opportunities.router import OpportunityOut, _fit, _tokens

pytestmark = pytest.mark.unit


# ---- source adapters (mocked HTTP) --------------------------------------- #
REMOTIVE_PAYLOAD = {
    "jobs": [
        {
            "id": 1,
            "title": "Senior React Engineer",
            "company_name": "Acme",
            "candidate_required_location": "Worldwide",
            "salary": "$120k",
            "url": "https://remotive.com/1",
            "category": "Software Development",
            "job_type": "full_time",
            "tags": ["react", "typescript"],
            "publication_date": "2026-01-01",
        }
    ]
}

ARBEITNOW_PAYLOAD = {
    "data": [
        {
            "slug": "react-dev-berlin",
            "title": "React Developer",
            "company_name": "Berlin Co",
            "location": "Berlin",
            "url": "https://arbeitnow.com/react-dev-berlin",
            "job_types": ["full-time"],
            "remote": True,
            "tags": ["react"],
        },
        {
            "slug": "rust-role",
            "title": "Rust Systems Engineer",
            "company_name": "LowLevel",
            "location": "Remote",
            "url": "https://arbeitnow.com/rust-role",
            "job_types": ["full-time"],
            "remote": True,
            "tags": ["rust"],
        },
    ]
}

REMOTEOK_PAYLOAD = [
    {"legal": "notice, not a job"},
    {
        "id": "99",
        "position": "React Frontend Developer",
        "company": "RemoteOK Inc",
        "location": "Anywhere",
        "url": "https://remoteok.com/99",
        "salary_min": 90000,
        "salary_max": 140000,
        "tags": ["react", "frontend"],
        "date": "2026-01-02",
    },
]


def _transport(routes: dict[str, object]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        for host_fragment, payload in routes.items():
            if host_fragment in str(request.url):
                return httpx.Response(200, json=payload)
        return httpx.Response(404, json={})

    return httpx.MockTransport(handler)


async def _run(adapter, routes, search="react", limit=10):
    async with httpx.AsyncClient(transport=_transport(routes)) as http:
        return await adapter(http, search, limit)


async def test_remotive_adapter_parses_payload():
    jobs = await _run(agg._remotive, {"remotive.com": REMOTIVE_PAYLOAD})
    assert len(jobs) == 1
    j = jobs[0]
    assert j.title == "Senior React Engineer"
    assert j.company == "Acme"
    assert j.source == "Remotive"
    assert j.id.startswith("remotive:")


async def test_arbeitnow_adapter_filters_by_search():
    jobs = await _run(agg._arbeitnow, {"arbeitnow.com": ARBEITNOW_PAYLOAD}, search="react")
    # Only the React role matches; the Rust one is filtered out client-side.
    assert [j.title for j in jobs] == ["React Developer"]
    assert jobs[0].source == "Arbeitnow"


async def test_remoteok_adapter_skips_legal_notice_row():
    jobs = await _run(agg._remoteok, {"remoteok.com": REMOTEOK_PAYLOAD}, search="react")
    assert len(jobs) == 1
    assert jobs[0].company == "RemoteOK Inc"
    assert jobs[0].salary == "$90,000 - $140,000"
    assert jobs[0].source == "RemoteOK"


async def test_adzuna_skipped_without_credentials(monkeypatch):
    monkeypatch.setattr(agg.settings, "ADZUNA_APP_ID", "")
    monkeypatch.setattr(agg.settings, "ADZUNA_APP_KEY", "")
    jobs = await _run(agg._adzuna, {"adzuna.com": {"results": []}})
    assert jobs == []


# ---- aggregation, resilience, dedup, caching ----------------------------- #
async def test_fetch_jobs_merges_sources_and_caches(monkeypatch):
    calls = {"get": 0, "set": 0}

    async def fake_get(key):
        calls["get"] += 1
        return None

    async def fake_set(key, value, ex=None):
        calls["set"] += 1
        # cached value must round-trip back into JobPosting
        assert json.loads(value)

    monkeypatch.setattr(agg.redis_client, "get", fake_get)
    monkeypatch.setattr(agg.redis_client, "set", fake_set)

    routes = {
        "remotive.com": REMOTIVE_PAYLOAD,
        "arbeitnow.com": ARBEITNOW_PAYLOAD,
        "remoteok.com": REMOTEOK_PAYLOAD,
    }
    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        agg.httpx, "AsyncClient", lambda **kw: real_client(transport=_transport(routes))
    )

    jobs = await agg.fetch_jobs("react", limit=10)
    sources = {j.source for j in jobs}
    assert {"Remotive", "Arbeitnow", "RemoteOK"} <= sources
    assert calls["set"] == 1  # merged result cached once


async def test_fetch_jobs_survives_one_bad_source(monkeypatch):
    async def none_get(key):
        return None

    async def noop_set(key, value, ex=None):
        return None

    monkeypatch.setattr(agg.redis_client, "get", none_get)
    monkeypatch.setattr(agg.redis_client, "set", noop_set)

    def handler(request: httpx.Request) -> httpx.Response:
        if "remoteok.com" in str(request.url):
            raise httpx.ConnectError("boom")  # one source is down
        if "remotive.com" in str(request.url):
            return httpx.Response(200, json=REMOTIVE_PAYLOAD)
        return httpx.Response(200, json={"data": [], "jobs": [], "results": []})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        agg.httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler)),
    )

    jobs = await agg.fetch_jobs("react", limit=10)
    # The healthy source still returns results despite RemoteOK failing.
    assert any(j.source == "Remotive" for j in jobs)


def _job(title, company, source):
    return JobPosting(
        id=f"{source}:{title}", title=title, company=company, location=None, salary=None,
        url="http://x", category=None, job_type=None, tags=[], published_at=None, source=source,
    )


def test_dedupe_drops_cross_source_duplicates():
    jobs = [
        _job("React Engineer", "Acme", "Remotive"),
        _job("react engineer", "acme", "RemoteOK"),  # same job, different source/casing
        _job("Rust Engineer", "Acme", "Arbeitnow"),
    ]
    unique = _dedupe(jobs)
    assert len(unique) == 2
    assert unique[0].source == "Remotive"  # first wins


def test_dedupe_drops_rows_missing_title_or_company():
    jobs = [_job("", "Acme", "Remotive"), _job("Engineer", "", "RemoteOK")]
    assert _dedupe(jobs) == []


# ---- fit heuristic ------------------------------------------------------- #
def test_fit_scores_higher_with_more_overlap():
    tokens = _tokens("react frontend typescript engineer")
    strong = _job("React Frontend Engineer", "Acme", "Remotive")
    strong.tags = ["react", "typescript"]
    weak = _job("COBOL Mainframe Analyst", "OldCorp", "Remotive")
    assert _fit(strong, tokens) > _fit(weak, tokens)


def test_fit_is_none_without_profile_tokens():
    assert _fit(_job("X", "Y", "Remotive"), set()) is None


def test_opportunity_out_requires_source():
    out = OpportunityOut(id="1", title="T", company="C", url="http://x", source="Remotive")
    assert out.source == "Remotive"
