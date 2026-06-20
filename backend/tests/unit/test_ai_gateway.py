"""Unit tests for AI Gateway helpers (cache-key determinism, JSON parsing)."""

from __future__ import annotations

import pytest

from app.ai.base import ChatMessage
from app.ai.gateway import AIGateway, GatewayResult
from app.ai.pricing import estimate_cost

pytestmark = pytest.mark.unit


def test_cache_key_is_deterministic_and_order_sensitive():
    msgs = [ChatMessage("system", "s"), ChatMessage("user", "u")]
    k1 = AIGateway._cache_key("gpt-4o", msgs, False)
    k2 = AIGateway._cache_key("gpt-4o", msgs, False)
    k3 = AIGateway._cache_key("gpt-4o", list(reversed(msgs)), False)
    assert k1 == k2
    assert k1 != k3
    assert k1.startswith("ai:cache:")


def test_gateway_result_parses_fenced_json():
    res = GatewayResult(
        content='```json\n{"score": 88}\n```',
        model="m",
        provider="anthropic",
        cached=False,
        total_tokens=10,
        cost_usd=0.0,
    )
    assert res.json() == {"score": 88}


def test_estimate_cost_known_model():
    cost = estimate_cost("gpt-4o-mini", 1_000_000, 1_000_000)
    assert cost == pytest.approx(0.15 + 0.60)
