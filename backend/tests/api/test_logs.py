from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.core.security import create_access_token


def _auth_headers(user_id: UUID) -> dict[str, str]:
    token = create_access_token(user_id, get_settings())
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_list_logs_filters_by_category(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    now = datetime.now(UTC)

    mock_db_conn.fetchrow = AsyncMock(
        side_effect=[
            {"id": user_id, "email": "owner@grepbase.io", "created_at": now},
            {
                "id": project_id,
                "owner_id": user_id,
                "name": "my-app",
                "schema_name": f"project_{project_id.hex}",
                "created_at": now,
            },
        ]
    )
    mock_db_conn.fetch = AsyncMock(
        return_value=[
            {
                "id": uuid4(),
                "project_id": project_id,
                "category": "function",
                "status": "ok",
                "message": "Invoked hello",
                "metadata": {"duration_ms": 12},
                "created_at": now,
            }
        ]
    )

    resp = await client.get(
        f"/api/v1/projects/{project_id}/logs?category=function",
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["category"] == "function"
    assert body[0]["metadata"]["duration_ms"] == 12
