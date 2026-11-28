from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.core.exceptions import GrepBaseError
from app.core.security import create_access_token
from app.services.function_service import FunctionService
from app.services.project_service import ProjectService


def _auth_headers(user_id: UUID) -> dict[str, str]:
    token = create_access_token(user_id, get_settings())
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_deploy_function_rejects_syntax_error(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    mock_db_conn.fetchrow = AsyncMock(
        return_value={"id": user_id, "email": "owner@grepbase.io", "created_at": datetime.now(UTC)}
    )
    resp = await client.post(
        f"/api/v1/projects/{project_id}/functions",
        json={"name": "broken", "code": "def handler(:\n    pass"},
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "INVALID_FUNCTION_CODE"


@pytest.mark.asyncio
async def test_list_secrets_hides_values(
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
    mock_db_conn.fetch = AsyncMock(return_value=[{"key": "STRIPE_KEY", "updated_at": now}])

    resp = await client.get(
        f"/api/v1/projects/{project_id}/functions/secrets",
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 200
    assert resp.json()[0]["key"] == "STRIPE_KEY"
    assert "value" not in resp.json()[0]


@pytest.mark.asyncio
async def test_invoke_function_executes_python_with_secrets(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    now = datetime.now(UTC)

    code = "def handler(event, env):\n    return {'greeting': f'Hi {event[\"name\"]}', 'has_key': env.get('API_KEY') == 's3cr3t'}"
    mock_db_conn.fetchrow = AsyncMock(
        return_value={
            "id": project_id,
            "owner_id": user_id,
            "name": "my-app",
            "schema_name": f"project_{project_id.hex}",
            "created_at": now,
        }
    )
    mock_db_conn.fetchval = AsyncMock(return_value=code)
    mock_db_conn.fetch = AsyncMock(return_value=[{"key": "API_KEY", "value": "s3cr3t"}])

    resp = await client.post(
        f"/api/v1/projects/{project_id}/functions/hello/invoke",
        json={"name": "GrepBase"},
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 200
    assert resp.json()["result"] == {"greeting": "Hi GrepBase", "has_key": True}


@pytest.mark.asyncio
async def test_invoke_function_timeout_returns_504(
    mock_db_pool: MagicMock,
    mock_db_conn: MagicMock,
) -> None:
    project_id = uuid4()
    mock_db_conn.fetchval = AsyncMock(
        return_value="import time\ndef handler(event, env):\n    time.sleep(2)\n    return {}"
    )
    mock_db_conn.fetch = AsyncMock(return_value=[])

    svc = FunctionService(mock_db_pool, ProjectService(mock_db_pool))
    with pytest.raises(GrepBaseError) as exc_info:
        await svc.invoke_function(project_id, "slow", {}, timeout_seconds=0.1)
    assert exc_info.value.status_code == 504
    assert exc_info.value.code == "FUNCTION_TIMEOUT"
