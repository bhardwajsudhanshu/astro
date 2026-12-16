"""Async Redis client for deterministic report caching and sliding-window rate limits."""

from __future__ import annotations

import json
import logging
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_redis_client: Redis | None = None


async def init_redis() -> Redis:
    """Initialize the global async Redis connection pool."""
    global _redis_client
    settings = get_settings()
    _redis_client = Redis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
        socket_connect_timeout=3.0,
        socket_timeout=3.0,
    )
    return _redis_client


async def close_redis() -> None:
    """Gracefully close the global Redis connection pool."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


def get_redis() -> Redis | None:
    """Return the active Redis client if initialized."""
    return _redis_client


async def cache_get_json(key: str) -> dict[str, Any] | None:
    """Fetch a cached JSON dict from Redis, failing open if Redis is unavailable."""
    client = get_redis()
    if client is None:
        return None
    try:
        raw = await client.get(key)
        if not raw:
            return None
        return json.loads(raw)
    except (RedisError, json.JSONDecodeError) as exc:
        logger.warning("Redis cache read failed for key=%s: %s", key, exc)
        return None


async def cache_set_json(key: str, value: dict[str, Any], ttl_seconds: int = 3600) -> None:
    """Store a JSON-serializable dict in Redis with TTL, failing open on errors."""
    client = get_redis()
    if client is None:
        return
    try:
        await client.set(key, json.dumps(value), ex=ttl_seconds)
    except (RedisError, TypeError) as exc:
        logger.warning("Redis cache write failed for key=%s: %s", key, exc)


async def check_rate_limit(
    key: str,
    max_requests: int,
    window_seconds: int,
) -> bool:
    """Return True if request is within limit; fails open if Redis is down."""
    client = get_redis()
    if client is None:
        return True
    try:
        count = await client.incr(key)
        if count == 1:
            await client.expire(key, window_seconds)
        return count <= max_requests
    except RedisError as exc:
        logger.warning("Redis rate-limit check failed for key=%s: %s", key, exc)
        return True
