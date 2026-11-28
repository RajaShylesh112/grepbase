from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import asyncpg
import redis.asyncio as aioredis
from fastapi import Depends, FastAPI

from app.api.v1.auth import router as auth_router
from app.api.v1.projects import router as projects_router
from app.api.v1.rest import router as rest_router
from app.core.config import Settings, get_settings
from app.core.db import create_db_pool, create_redis_client, get_db_pool, get_redis
from app.core.exception_handlers import register_exception_handlers
from app.core.exceptions import ServiceUnavailableError


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize and tear down database and cache connections."""
    settings: Settings = get_settings()
    app.state.db_pool = await create_db_pool(settings.database_url)
    app.state.redis = create_redis_client(settings.redis_url)
    try:
        yield
    finally:
        await app.state.redis.aclose()
        await app.state.db_pool.close()


def create_app() -> FastAPI:
    """Construct the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title="GrepBase API",
        version="0.1.0",
        debug=settings.debug,
        lifespan=lifespan,
    )
    register_exception_handlers(app)

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(projects_router, prefix="/api/v1")
    app.include_router(rest_router, prefix="/api/v1")

    @app.get("/health", tags=["system"])
    async def health_check(
        pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
        redis_client: Annotated[aioredis.Redis, Depends(get_redis)],
    ) -> dict[str, str]:
        """Verify PostgreSQL and Redis connectivity."""
        try:
            async with pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
        except Exception as exc:
            raise ServiceUnavailableError("PostgreSQL is unreachable.") from exc

        try:
            await redis_client.ping()
        except Exception as exc:
            raise ServiceUnavailableError("Redis is unreachable.") from exc

        return {"status": "ok"}

    return app


app = create_app()
