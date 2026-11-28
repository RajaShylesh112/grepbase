from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import asyncpg
import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.core.security import create_access_token


def _auth_headers(user_id: UUID) -> dict[str, str]:
    token = create_access_token(user_id, get_settings())
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_create_project_provisions_schema(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"

    # 1st fetchrow: get_current_user, 2nd: INSERT projects, 3rd & 4th: INSERT api_keys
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
                "id": uuid4(),
                "project_id": project_id,
                "name": "Default anon key",
                "role": "anon",
                "key_prefix": "gb_anon_12345678",
                "revoked_at": None,
                "created_at": now,
            },
            {
                "id": uuid4(),
                "project_id": project_id,
                "name": "Default service_role key",
                "role": "service_role",
                "key_prefix": "gb_service_12345",
                "revoked_at": None,
                "created_at": now,
            },
        ]
    )
    mock_db_conn.execute = AsyncMock(return_value="CREATE SCHEMA")

    response = await client.post(
        "/api/v1/projects",
        json={"name": "my-app"},
        headers=_auth_headers(user_id),
    )
    assert response.status_code == 201
    assert response.json()["schema_name"] == schema_name
    assert any("CREATE SCHEMA" in str(call.args[0]) for call in mock_db_conn.execute.call_args_list)


@pytest.mark.asyncio
async def test_get_project_forbidden_for_non_owner(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    requester_id = uuid4()
    other_owner_id = uuid4()
    project_id = uuid4()

    mock_db_conn.fetchrow = AsyncMock(
        side_effect=[
            {"id": requester_id, "email": "other@grepbase.io", "created_at": datetime.now(UTC)},
            {
                "id": project_id,
                "owner_id": other_owner_id,
                "name": "secret-app",
                "schema_name": f"project_{project_id.hex}",
                "created_at": datetime.now(UTC),
            },
        ]
    )

    response = await client.get(
        f"/api/v1/projects/{project_id}",
        headers=_auth_headers(requester_id),
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_execute_sql_creates_table_in_project_schema(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"

    mock_db_conn.fetchrow = AsyncMock(
        side_effect=[
            {"id": user_id, "email": "owner@grepbase.io", "created_at": datetime.now(UTC)},
            {
                "id": project_id,
                "owner_id": user_id,
                "name": "my-app",
                "schema_name": schema_name,
                "created_at": datetime.now(UTC),
            },
        ]
    )
    stmt = AsyncMock()
    stmt.get_attributes = MagicMock(return_value=[])
    mock_db_conn.prepare = AsyncMock(return_value=stmt)
    mock_db_conn.execute = AsyncMock(return_value="CREATE TABLE")

    response = await client.post(
        f"/api/v1/projects/{project_id}/sql",
        json={"sql": "CREATE TABLE todos (id SERIAL PRIMARY KEY, title TEXT NOT NULL);"},
        headers=_auth_headers(user_id),
    )
    assert response.status_code == 200
    assert response.json()["command"] == "CREATE TABLE"
    first_exec = mock_db_conn.execute.call_args_list[0].args[0]
    assert f'SET LOCAL search_path TO "{schema_name}"' == first_exec


@pytest.mark.asyncio
async def test_execute_sql_invalid_syntax_returns_400(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"

    mock_db_conn.fetchrow = AsyncMock(
        side_effect=[
            {"id": user_id, "email": "owner@grepbase.io", "created_at": datetime.now(UTC)},
            {
                "id": project_id,
                "owner_id": user_id,
                "name": "my-app",
                "schema_name": schema_name,
                "created_at": datetime.now(UTC),
            },
        ]
    )
    mock_db_conn.execute = AsyncMock(return_value="SET")
    mock_db_conn.prepare = AsyncMock(side_effect=asyncpg.PostgresSyntaxError("syntax error"))

    response = await client.post(
        f"/api/v1/projects/{project_id}/sql",
        json={"sql": "SELEC * FORM todos;"},
        headers=_auth_headers(user_id),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "SQL_EXECUTION_ERROR"


@pytest.mark.asyncio
async def test_delete_project_drops_schema_cascade(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"

    mock_db_conn.fetchrow = AsyncMock(
        side_effect=[
            {"id": user_id, "email": "owner@grepbase.io", "created_at": datetime.now(UTC)},
            {
                "id": project_id,
                "owner_id": user_id,
                "name": "my-app",
                "schema_name": schema_name,
                "created_at": datetime.now(UTC),
            },
        ]
    )
    mock_db_conn.execute = AsyncMock(return_value="DELETE 1")

    response = await client.delete(
        f"/api/v1/projects/{project_id}",
        headers=_auth_headers(user_id),
    )
    assert response.status_code == 204
    executed_sqls = [str(c.args[0]) for c in mock_db_conn.execute.call_args_list]
    assert f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE' in executed_sqls
