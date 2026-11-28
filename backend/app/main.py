from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import asyncpg
import redis.asyncio as aioredis
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.ai import router as ai_router
from app.api.v1.api_keys import router as api_keys_router
from app.api.v1.auth import router as auth_router
from app.api.v1.functions import router as functions_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.logs import router as logs_router
from app.api.v1.projects import router as projects_router
from app.api.v1.realtime import router as realtime_router
from app.api.v1.rest import router as rest_router
from app.api.v1.rls import router as rls_router
from app.api.v1.storage import router as storage_router
from app.core.config import Settings, get_settings
from app.core.db import create_db_pool, create_redis_client, get_db_pool, get_redis
from app.core.exception_handlers import register_exception_handlers
from app.core.exceptions import ServiceUnavailableError
from app.services.realtime_service import RealtimeManager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize and tear down database, cache, and realtime listener connections."""
    settings: Settings = get_settings()
    app.state.db_pool = await create_db_pool(settings.database_url)
    app.state.redis = create_redis_client(settings.redis_url)
    app.state.realtime_manager = RealtimeManager()

    listener_conn: asyncpg.Connection | None = None
    try:
        listener_conn = await asyncpg.connect(dsn=settings.database_url)

        def _on_notify(
            _conn: asyncpg.Connection,
            _pid: int,
            _channel: str,
            payload: str,
        ) -> None:
            asyncio.create_task(app.state.realtime_manager.dispatch_pg_notification(payload))

        await listener_conn.add_listener("grepbase_realtime", _on_notify)
        yield
    finally:
        if listener_conn is not None:
            await listener_conn.close()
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

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(projects_router, prefix="/api/v1")
    app.include_router(api_keys_router, prefix="/api/v1")
    app.include_router(rls_router, prefix="/api/v1")
    app.include_router(storage_router, prefix="/api/v1")
    app.include_router(realtime_router, prefix="/api/v1")
    app.include_router(jobs_router, prefix="/api/v1")
    app.include_router(functions_router, prefix="/api/v1")
    app.include_router(logs_router, prefix="/api/v1")
    app.include_router(ai_router, prefix="/api/v1")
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
