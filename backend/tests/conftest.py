from __future__ import annotations

import os
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("DATABASE_URL", "postgresql://grepbase:test@localhost:5432/grepbase")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-unit-tests-only")

from app.main import create_app


@pytest.fixture
def mock_db_conn() -> MagicMock:
    conn = AsyncMock()
    conn.fetchval = AsyncMock(return_value=1)

    tx_cm = AsyncMock()
    tx_cm.__aenter__ = AsyncMock(return_value=None)
    tx_cm.__aexit__ = AsyncMock(return_value=False)
    conn.transaction = MagicMock(return_value=tx_cm)
    return conn


@pytest.fixture
def mock_db_pool(mock_db_conn: MagicMock) -> MagicMock:
    acquire_cm = AsyncMock()
    acquire_cm.__aenter__ = AsyncMock(return_value=mock_db_conn)
    acquire_cm.__aexit__ = AsyncMock(return_value=False)

    pool = MagicMock()
    pool.acquire = MagicMock(return_value=acquire_cm)
    return pool


@pytest.fixture
def mock_redis() -> AsyncMock:
    client = AsyncMock()
    client.ping = AsyncMock(return_value=True)
    return client


@pytest.fixture
async def client(mock_db_pool: MagicMock, mock_redis: AsyncMock) -> AsyncIterator[AsyncClient]:
    app = create_app()
    app.state.db_pool = mock_db_pool
    app.state.redis = mock_redis
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as async_client:
        yield async_client
