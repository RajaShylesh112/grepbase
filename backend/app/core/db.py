from __future__ import annotations

import asyncpg
import redis.asyncio as aioredis
from fastapi import Request


async def create_db_pool(database_url: str) -> asyncpg.Pool:
    """Create an asyncpg connection pool."""
    return await asyncpg.create_pool(dsn=database_url, min_size=1, max_size=10)


def create_redis_client(redis_url: str) -> aioredis.Redis:
    """Create an async Redis client."""
    return aioredis.from_url(redis_url, decode_responses=True)


def get_db_pool(request: Request) -> asyncpg.Pool:
    """FastAPI dependency returning the app's asyncpg pool."""
    return request.app.state.db_pool


def get_redis(request: Request) -> aioredis.Redis:
    """FastAPI dependency returning the app's Redis client."""
    return request.app.state.redis
