"""Redis-backed fixed-window rate limiting for login and other sensitive endpoints.

docs/security.md §1: login is rate-limited per IP and per account, with audit logging of
repeated failures.
"""

from __future__ import annotations

from redis.asyncio import Redis

from app.core.exceptions import RateLimitedError


async def enforce_rate_limit(
    redis: Redis, *, key: str, limit: int, window_seconds: int
) -> None:
    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, window_seconds)
    if current > limit:
        raise RateLimitedError("Too many attempts. Please try again later.")
