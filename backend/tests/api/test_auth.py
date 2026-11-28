from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import asyncpg
import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.core.security import create_access_token, create_refresh_token, hash_password


@pytest.mark.asyncio
async def test_signup_returns_201_without_password_hash(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    mock_db_conn.fetchrow = AsyncMock(
        return_value={
            "id": user_id,
            "email": "dev@grepbase.io",
            "created_at": datetime.now(UTC),
        }
    )

    response = await client.post(
        "/api/v1/auth/signup",
        json={"email": "dev@grepbase.io", "password": "strongpassword123"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == str(user_id)
    assert data["email"] == "dev@grepbase.io"
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_signup_duplicate_email_returns_409(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    mock_db_conn.fetchrow = AsyncMock(side_effect=asyncpg.UniqueViolationError("duplicate"))

    response = await client.post(
        "/api/v1/auth/signup",
        json={"email": "dev@grepbase.io", "password": "strongpassword123"},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


@pytest.mark.asyncio
async def test_login_returns_tokens(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    mock_db_conn.fetchrow = AsyncMock(
        return_value={
            "id": user_id,
            "email": "dev@grepbase.io",
            "password_hash": hash_password("strongpassword123"),
        }
    )

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "dev@grepbase.io", "password": "strongpassword123"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]


@pytest.mark.asyncio
async def test_login_wrong_password_returns_401(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    mock_db_conn.fetchrow = AsyncMock(
        return_value={
            "id": uuid4(),
            "email": "dev@grepbase.io",
            "password_hash": hash_password("correct-password"),
        }
    )

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "dev@grepbase.io", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.asyncio
async def test_refresh_returns_new_access_token(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    mock_db_conn.fetchval = AsyncMock(return_value=1)
    token = create_refresh_token(user_id, get_settings())

    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": token})
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


@pytest.mark.asyncio
async def test_refresh_invalid_token_returns_401(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "not-a-valid-jwt"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_TOKEN"


@pytest.mark.asyncio
async def test_me_returns_current_user(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    mock_db_conn.fetchrow = AsyncMock(
        return_value={
            "id": user_id,
            "email": "dev@grepbase.io",
            "created_at": datetime.now(UTC),
        }
    )
    access_token = create_access_token(user_id, get_settings())

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 200
    assert response.json()["id"] == str(user_id)
    assert response.json()["email"] == "dev@grepbase.io"
