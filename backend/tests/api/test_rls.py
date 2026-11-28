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
async def test_create_and_list_rls_policy(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"
    now = datetime.now(UTC)

    mock_db_conn.fetchrow = AsyncMock(
        side_effect=[
            {"id": user_id, "email": "owner@grepbase.io", "created_at": now},
            {
                "id": project_id,
                "owner_id": user_id,
                "name": "my-app",
                "schema_name": schema_name,
                "created_at": now,
            },
            {
                "policyname": "owner_only",
                "cmd": "SELECT",
                "qual": "user_id = current_setting('app.current_user_id', true)",
                "with_check": None,
            },
        ]
    )
    mock_db_conn.fetchval = AsyncMock(return_value=1)
    mock_db_conn.execute = AsyncMock(return_value="CREATE POLICY")

    resp = await client.post(
        f"/api/v1/projects/{project_id}/tables/todos/policies",
        json={
            "name": "owner_only",
            "command": "SELECT",
            "using_expr": "user_id = current_setting('app.current_user_id', true)",
        },
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 201
    assert resp.json()["policyname"] == "owner_only"
    executed = [str(c.args[0]) for c in mock_db_conn.execute.call_args_list]
    assert any("ENABLE ROW LEVEL SECURITY" in sql for sql in executed)
    assert any('CREATE POLICY "owner_only"' in sql for sql in executed)


@pytest.mark.asyncio
async def test_anon_apikey_sets_local_role_and_claims(
    client: AsyncClient,
    mock_db_conn: MagicMock,
    mock_redis: AsyncMock,
) -> None:
    project_id = uuid4()
    user_id = uuid4()
    schema_name = f"project_{project_id.hex}"
    mock_redis.get = AsyncMock(return_value=None)
    mock_redis.setex = AsyncMock(return_value=True)

    # 1st fetchrow: resolve_api_key
    mock_db_conn.fetchrow = AsyncMock(
        return_value={"project_id": project_id, "role": "anon", "schema_name": schema_name}
    )
    mock_db_conn.fetch = AsyncMock(
        side_effect=[
            [{"column_name": "id", "data_type": "integer"}],
            [],
        ]
    )
    mock_db_conn.fetchval = AsyncMock(return_value=0)
    mock_db_conn.execute = AsyncMock(return_value="SET")

    token = create_access_token(user_id, get_settings())
    resp = await client.get(
        f"/api/v1/projects/{project_id}/rest/todos",
        headers={"apikey": "gb_anon_test_key", "Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    executed = [str(c.args[0]) for c in mock_db_conn.execute.call_args_list]
    assert "SET LOCAL ROLE grepbase_authenticated" in executed
    assert any("set_config('app.current_user_id'" in sql for sql in executed)
