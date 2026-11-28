from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_health_returns_503_when_db_unreachable(
    client: AsyncClient,
    mock_db_pool: MagicMock,
) -> None:
    conn = mock_db_pool.acquire.return_value.__aenter__.return_value
    conn.fetchval = AsyncMock(side_effect=ConnectionError("db down"))

    response = await client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "SERVICE_UNAVAILABLE"
