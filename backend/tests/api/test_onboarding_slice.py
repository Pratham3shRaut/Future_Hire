"""End-to-end test of the onboarding vertical slice.

Register → upload resume → submit onboarding → run pipeline → dashboard shows
real generated data (no AI keys required; engines use heuristic fallback).
"""

from __future__ import annotations

import io

import pytest

pytestmark = [pytest.mark.api, pytest.mark.integration]

AUTH = "/api/v1/auth"
API = "/api/v1"

RESUME_TEXT = b"""John Doe
Software Engineer

Experience:
- Built a React and TypeScript dashboard, improved load time by 40%
- Shipped a FastAPI + PostgreSQL backend handling 2000 requests/sec
- Reduced AWS costs by 30% via Docker optimization

Skills: Python, JavaScript, TypeScript, React, FastAPI, PostgreSQL, Docker, Git
"""


async def _auth_headers(client) -> dict:
    await client.post(
        f"{AUTH}/register",
        json={"email": "grad@uni.edu", "password": "Sup3rSecret!", "full_name": "New Grad"},
    )
    login = await client.post(
        f"{AUTH}/login", json={"email": "grad@uni.edu", "password": "Sup3rSecret!"}
    )
    token = login.json()["data"]["tokens"]["accessToken"]
    return {"Authorization": f"Bearer {token}"}


async def test_full_onboarding_populates_dashboard(client):
    headers = await _auth_headers(client)

    # Upload a resume
    files = {"file": ("resume.txt", io.BytesIO(RESUME_TEXT), "text/plain")}
    up = await client.post(f"{API}/resume/upload", headers=headers, files=files)
    assert up.status_code == 200, up.text
    assert up.json()["data"]["version"] == 1

    # Submit onboarding
    sub = await client.post(
        f"{API}/onboarding/submit",
        headers=headers,
        json={
            "targetRole": "Full Stack Developer",
            "expectedSalary": "₹12-18 LPA",
            "careerGoal": "Land a product company role",
            "githubUrl": "https://github.com/newgrad",
        },
    )
    assert sub.status_code == 200, sub.text

    # Run the pipeline synchronously (demo/test path)
    run = await client.post(f"{API}/onboarding/run-now", headers=headers)
    assert run.status_code == 200, run.text
    steps = run.json()["data"]["completed_steps"]
    # Engines that work from the user's real signals (no AI key in tests).
    assert "resume_analysis" in steps
    assert "job_readiness" in steps
    assert "career_gps" in steps

    # Dashboard reflects real generated data (no mock/dummy fallback).
    dash = await client.get(f"{API}/dashboard", headers=headers)
    assert dash.status_code == 200, dash.text
    data = dash.json()["data"]

    assert data["user"]["targetRole"] == "Full Stack Developer"
    assert data["readiness"]["score"] > 0                 # computed from resume ATS
    assert len(data["placementProbability"]) >= 1          # target role, from readiness
    assert len(data["skillRadar"]) == 6                    # six canonical axes
    # Roadmap is empty here: no AI key + no cohort gaps → nothing fabricated.
    assert isinstance(data["roadmap"], list)


async def test_resume_analysis_endpoint(client):
    headers = await _auth_headers(client)
    files = {"file": ("resume.txt", io.BytesIO(RESUME_TEXT), "text/plain")}
    await client.post(f"{API}/resume/upload", headers=headers, files=files)

    analyze = await client.post(
        f"{API}/resume/analyze", headers=headers, data={"target_role": "Backend Engineer"}
    )
    assert analyze.status_code == 200, analyze.text
    d = analyze.json()["data"]
    assert d["status"] == "completed"
    assert d["ats"] is not None
    assert isinstance(d["missing"], list)
