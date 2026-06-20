"""AI diagnostics endpoints. With no AI key configured (test env), status
reports heuristic mode and ping reports no provider — neither makes a network
call.
"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.api, pytest.mark.integration]

AUTH = "/api/v1/auth"


async def _token(client) -> str:
    await client.post(
        f"{AUTH}/register",
        json={"email": "diag@uni.edu", "password": "Sup3rSecret!", "full_name": "Diag User"},
    )
    login = await client.post(
        f"{AUTH}/login", json={"email": "diag@uni.edu", "password": "Sup3rSecret!"}
    )
    return login.json()["data"]["tokens"]["accessToken"]


async def test_ai_status_reports_heuristic_mode_without_key(client):
    headers = {"Authorization": f"Bearer {await _token(client)}"}
    resp = await client.get("/api/v1/ai/status", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["aiEnabled"] is False
    assert data["configuredProviders"] == []
    assert "heuristic" in data["note"].lower()


async def test_ai_ping_without_key_returns_not_ok(client):
    headers = {"Authorization": f"Bearer {await _token(client)}"}
    resp = await client.post("/api/v1/ai/ping", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["ok"] is False
    assert "GEMINI_API_KEY" in data["detail"]


async def test_ai_status_requires_auth(client):
    resp = await client.get("/api/v1/ai/status")
    assert resp.status_code == 401
