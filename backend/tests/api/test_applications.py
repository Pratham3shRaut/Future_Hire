"""Job Application Tracker — real CRUD + Kanban board (no AI, no dummy data)."""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.api, pytest.mark.integration]

AUTH = "/api/v1/auth"
API = "/api/v1"


async def _headers(client) -> dict:
    await client.post(
        f"{AUTH}/register",
        json={"email": "kanban@uni.edu", "password": "Sup3rSecret!", "full_name": "Kan Ban"},
    )
    login = await client.post(
        f"{AUTH}/login", json={"email": "kanban@uni.edu", "password": "Sup3rSecret!"}
    )
    return {"Authorization": f"Bearer {login.json()['data']['tokens']['accessToken']}"}


async def test_empty_board_has_no_dummy_data(client):
    headers = await _headers(client)
    board = await client.get(f"{API}/applications/board", headers=headers)
    assert board.status_code == 200
    data = board.json()["data"]
    assert data["wishlist"] == []
    assert data["applied"] == []
    assert data["counts"]["wishlist"] == 0


async def test_create_move_and_board(client):
    headers = await _headers(client)

    created = await client.post(
        f"{API}/applications",
        headers=headers,
        json={"company": "Stripe", "role": "SWE", "salary": "$165k", "fitScore": 79},
    )
    assert created.status_code == 201, created.text
    app = created.json()["data"]
    assert app["company"] == "Stripe"
    assert app["stage"] == "wishlist"

    moved = await client.patch(
        f"{API}/applications/{app['id']}", headers=headers, json={"stage": "applied"}
    )
    assert moved.status_code == 200
    assert moved.json()["data"]["stage"] == "applied"
    assert moved.json()["data"]["appliedAt"] is not None

    board = await client.get(f"{API}/applications/board", headers=headers)
    data = board.json()["data"]
    assert len(data["applied"]) == 1
    assert data["applied"][0]["company"] == "Stripe"
    assert data["counts"]["applied"] == 1

    deleted = await client.delete(f"{API}/applications/{app['id']}", headers=headers)
    assert deleted.status_code == 200
    board2 = await client.get(f"{API}/applications/board", headers=headers)
    assert board2.json()["data"]["counts"]["applied"] == 0


async def test_achievements_compute_from_real_activity(client):
    headers = await _headers(client)
    resp = await client.get(f"{API}/achievements", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data) >= 8  # catalog seeded
    # Brand-new user with no activity: nothing unlocked, no fabricated progress.
    assert all(a["unlocked"] is False for a in data)
