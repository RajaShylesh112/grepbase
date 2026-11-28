from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.core.security import create_access_token
from app.services.api_key_service import hash_api_key


def _auth_headers(user_id: UUID) -> dict[str, str]:
    token = create_access_token(user_id, get_settings())
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_list_api_keys_returns_metadata_without_plaintext(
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
                "name": "Default anon key",
                "role": "anon",
                "key_prefix": "gb_anon_abcdef12",
                "revoked_at": None,
                "created_at": now,
            }
        ]
    )

    resp = await client.get(
        f"/api/v1/projects/{project_id}/keys",
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["role"] == "anon"
    assert "plaintext_key" not in body[0]


@pytest.mark.asyncio
async def test_rotate_api_key_returns_new_plaintext_and_invalidates_cache(
    client: AsyncClient,
    mock_db_conn: MagicMock,
    mock_redis: AsyncMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    key_id = uuid4()
    now = datetime.now(UTC)
    old_hash = hash_api_key("gb_anon_old_key")
    mock_redis.delete = AsyncMock(return_value=1)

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
            {"id": key_id, "role": "anon", "name": "Default anon key", "key_hash": old_hash},
            {
                "id": key_id,
                "project_id": project_id,
                "name": "Default anon key",
                "role": "anon",
                "key_prefix": "gb_anon_newprefx",
                "revoked_at": None,
                "created_at": now,
            },
        ]
    )

    resp = await client.post(
        f"/api/v1/projects/{project_id}/keys/{key_id}/rotate",
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 200
    assert resp.json()["plaintext_key"].startswith("gb_anon_")
    mock_redis.delete.assert_awaited_once_with(f"apikey:{old_hash}")


@pytest.mark.asyncio
async def test_revoke_api_key_returns_204(
    client: AsyncClient,
    mock_db_conn: MagicMock,
    mock_redis: AsyncMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    key_id = uuid4()
    now = datetime.now(UTC)
    old_hash = hash_api_key("gb_anon_old_key")
    mock_redis.delete = AsyncMock(return_value=1)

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
    mock_db_conn.fetchval = AsyncMock(return_value=old_hash)

    resp = await client.delete(
        f"/api/v1/projects/{project_id}/keys/{key_id}",
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 204
    mock_redis.delete.assert_awaited_once_with(f"apikey:{old_hash}")
