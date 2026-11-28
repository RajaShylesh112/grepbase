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
async def test_rest_insert_and_list_rows(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"
    user_row = {"id": user_id, "email": "owner@grepbase.io", "created_at": datetime.now(UTC)}
    project_row = {
        "id": project_id,
        "owner_id": user_id,
        "name": "my-app",
        "schema_name": schema_name,
        "created_at": datetime.now(UTC),
    }

    # POST /rest/todos: auth -> get_owned_project -> INSERT RETURNING *
    mock_db_conn.fetchrow = AsyncMock(
        side_effect=[
            user_row,
            project_row,
            {"id": 1, "title": "Ship Week 1", "done": False},
        ]
    )
    mock_db_conn.fetch = AsyncMock(
        return_value=[
            {"column_name": "id", "data_type": "integer"},
            {"column_name": "title", "data_type": "text"},
            {"column_name": "done", "data_type": "boolean"},
        ]
    )

    insert_resp = await client.post(
        f"/api/v1/projects/{project_id}/rest/todos",
        json={"title": "Ship Week 1"},
        headers=_auth_headers(user_id),
    )
    assert insert_resp.status_code == 201
    assert insert_resp.json()["title"] == "Ship Week 1"

    # GET /rest/todos: auth -> get_owned_project; fetch -> columns + rows; fetchval -> count
    mock_db_conn.fetchrow = AsyncMock(side_effect=[user_row, project_row])
    mock_db_conn.fetch = AsyncMock(
        side_effect=[
            [{"column_name": "id", "data_type": "integer"}],
            [{"id": 1, "title": "Ship Week 1", "done": False}],
        ]
    )
    mock_db_conn.fetchval = AsyncMock(return_value=1)

    list_resp = await client.get(
        f"/api/v1/projects/{project_id}/rest/todos",
        headers=_auth_headers(user_id),
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1
    assert list_resp.json()["data"][0]["title"] == "Ship Week 1"


@pytest.mark.asyncio
async def test_rest_unknown_table_returns_404(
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
    mock_db_conn.fetch = AsyncMock(return_value=[])

    response = await client.get(
        f"/api/v1/projects/{project_id}/rest/nonexistent",
        headers=_auth_headers(user_id),
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "TABLE_NOT_FOUND"


@pytest.mark.asyncio
async def test_rest_rejects_sql_injection_table_name(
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

    response = await client.get(
        f"/api/v1/projects/{project_id}/rest/todos; DROP TABLE users;--",
        headers=_auth_headers(user_id),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_IDENTIFIER"


@pytest.mark.asyncio
async def test_rest_delete_missing_row_returns_404(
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
    mock_db_conn.fetch = AsyncMock(return_value=[{"column_name": "id", "data_type": "integer"}])
    mock_db_conn.fetchval = AsyncMock(side_effect=["id", None])

    response = await client.delete(
        f"/api/v1/projects/{project_id}/rest/todos/999",
        headers=_auth_headers(user_id),
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ROW_NOT_FOUND"
