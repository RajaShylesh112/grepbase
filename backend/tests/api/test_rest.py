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
async def test_rest_insert_and_list_rows_with_filters_sort_select(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"
    project_row = {
        "id": project_id,
        "owner_id": user_id,
        "name": "my-app",
        "schema_name": schema_name,
        "created_at": datetime.now(UTC),
    }

    mock_db_conn.fetchrow = AsyncMock(
        side_effect=[
            project_row,
            {"id": 1, "title": "Ship Week 2", "done": False},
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
        json={"title": "Ship Week 2"},
        headers=_auth_headers(user_id),
    )
    assert insert_resp.status_code == 201
    assert insert_resp.json()["title"] == "Ship Week 2"

    mock_db_conn.fetchrow = AsyncMock(return_value=project_row)
    mock_db_conn.fetch = AsyncMock(
        side_effect=[
            [
                {"column_name": "id", "data_type": "integer"},
                {"column_name": "title", "data_type": "text"},
                {"column_name": "done", "data_type": "boolean"},
            ],
            [{"id": 1, "title": "Ship Week 2"}],
        ]
    )
    mock_db_conn.fetchval = AsyncMock(return_value=1)

    list_resp = await client.get(
        f"/api/v1/projects/{project_id}/rest/todos?done=eq.false&order=id.desc&select=id,title",
        headers=_auth_headers(user_id),
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1
    assert list_resp.json()["data"] == [{"id": 1, "title": "Ship Week 2"}]


@pytest.mark.asyncio
async def test_rest_invalid_filter_operator_returns_400(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"

    mock_db_conn.fetchrow = AsyncMock(
        return_value={
            "id": project_id,
            "owner_id": user_id,
            "name": "my-app",
            "schema_name": schema_name,
            "created_at": datetime.now(UTC),
        }
    )
    mock_db_conn.fetch = AsyncMock(return_value=[{"column_name": "title", "data_type": "text"}])

    resp = await client.get(
        f"/api/v1/projects/{project_id}/rest/todos?title=hack.1",
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "INVALID_FILTER"


@pytest.mark.asyncio
async def test_rpc_invokes_function_in_project_schema(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"

    mock_db_conn.fetchrow = AsyncMock(
        return_value={
            "id": project_id,
            "owner_id": user_id,
            "name": "my-app",
            "schema_name": schema_name,
            "created_at": datetime.now(UTC),
        }
    )
    mock_db_conn.fetchval = AsyncMock(return_value=1)
    mock_db_conn.fetch = AsyncMock(return_value=[{"add_numbers": 5}])

    resp = await client.post(
        f"/api/v1/projects/{project_id}/rpc/add_numbers",
        json={"a": 2, "b": 3},
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 200
    assert resp.json() == [{"add_numbers": 5}]


@pytest.mark.asyncio
async def test_rest_unknown_table_returns_404(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"

    mock_db_conn.fetchrow = AsyncMock(
        return_value={
            "id": project_id,
            "owner_id": user_id,
            "name": "my-app",
            "schema_name": schema_name,
            "created_at": datetime.now(UTC),
        }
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
        return_value={
            "id": project_id,
            "owner_id": user_id,
            "name": "my-app",
            "schema_name": schema_name,
            "created_at": datetime.now(UTC),
        }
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
        return_value={
            "id": project_id,
            "owner_id": user_id,
            "name": "my-app",
            "schema_name": schema_name,
            "created_at": datetime.now(UTC),
        }
    )
    mock_db_conn.fetch = AsyncMock(return_value=[{"column_name": "id", "data_type": "integer"}])
    mock_db_conn.fetchval = AsyncMock(side_effect=["id", None])

    response = await client.delete(
        f"/api/v1/projects/{project_id}/rest/todos/999",
        headers=_auth_headers(user_id),
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ROW_NOT_FOUND"
