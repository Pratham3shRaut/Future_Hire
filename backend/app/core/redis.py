"""Shared async Redis client (cache, rate limiting, AI response cache)."""

from __future__ import annotations

import redis.asyncio as aioredis

from app.core.config import settings

redis_client: aioredis.Redis = aioredis.from_url(
    settings.redis_url,
    encoding="utf-8",
    decode_responses=True,
    health_check_interval=30,
)


async def get_redis() -> aioredis.Redis:
    """FastAPI dependency for the shared Redis connection pool."""
    return redis_client
