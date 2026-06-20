"""API/integration test for the auth happy path + guards.

Requires Postgres (see conftest). Marked ``integration``.
"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.api, pytest.mark.integration]

PREFIX = "/api/v1/auth"


async def test_health_ok(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


async def test_register_login_me_flow(client):
    # Register
    reg = await client.post(
        f"{PREFIX}/register",
        json={"email": "ada@uni.edu", "password": "Sup3rSecret!", "full_name": "Ada Lovelace"},
    )
    assert reg.status_code == 201, reg.text
    body = reg.json()
    assert body["success"] is True
    assert body["data"]["email"] == "ada@uni.edu"
    assert body["data"]["status"] == "pending"

    # Login
    login = await client.post(
        f"{PREFIX}/login",
        json={"email": "ada@uni.edu", "password": "Sup3rSecret!"},
    )
    assert login.status_code == 200, login.text
    tokens = login.json()["data"]["tokens"]
    assert tokens["accessToken"]
    assert tokens["refreshToken"]

    # Authenticated /me
    me = await client.get(
        f"{PREFIX}/me",
        headers={"Authorization": f"Bearer {tokens['accessToken']}"},
    )
    assert me.status_code == 200
    assert me.json()["data"]["fullName"] == "Ada Lovelace"


async def test_duplicate_email_conflicts(client):
    payload = {"email": "dup@uni.edu", "password": "Sup3rSecret!", "full_name": "Dup User"}
    first = await client.post(f"{PREFIX}/register", json=payload)
    assert first.status_code == 201
    second = await client.post(f"{PREFIX}/register", json=payload)
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "conflict"


async def test_wrong_password_rejected(client):
    await client.post(
        f"{PREFIX}/register",
        json={"email": "bob@uni.edu", "password": "Sup3rSecret!", "full_name": "Bob"},
    )
    bad = await client.post(f"{PREFIX}/login", json={"email": "bob@uni.edu", "password": "nope"})
    assert bad.status_code == 401


async def test_me_requires_token(client):
    resp = await client.get(f"{PREFIX}/me")
    assert resp.status_code == 401
