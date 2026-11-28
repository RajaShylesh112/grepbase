from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1.ai import get_ai_service
from app.core.config import get_settings
from app.core.security import create_access_token
from app.main import create_app
from app.services.ai.ai_service import AIService
from app.services.project_service import ProjectService


def _auth_headers(user_id: UUID) -> dict[str, str]:
    token = create_access_token(user_id, get_settings())
    return {"Authorization": f"Bearer {token}"}


class _FakeAIProvider:
    def __init__(self, response: str) -> None:
        self._response = response

    async def generate(self, prompt: str) -> str:
        return self._response


@pytest.mark.asyncio
async def test_ai_returns_503_when_provider_unconfigured(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    mock_db_conn.fetchrow = AsyncMock(
        return_value={"id": user_id, "email": "owner@grepbase.io", "created_at": datetime.now(UTC)}
    )
    resp = await client.post(
        f"/api/v1/projects/{project_id}/ai/schema",
        json={"prompt": "a todos table"},
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "AI_PROVIDER_UNAVAILABLE"


@pytest.mark.asyncio
async def test_ai_schema_validates_and_rejects_destructive_sql(
    mock_db_pool: MagicMock,
    mock_db_conn: MagicMock,
    mock_redis: AsyncMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    now = datetime.now(UTC)

    app = create_app()
    app.state.db_pool = mock_db_pool
    app.state.redis = mock_redis

    # 1) Destructive SQL rejected
    app.dependency_overrides[get_ai_service] = lambda: AIService(
        mock_db_pool,
        ProjectService(mock_db_pool),
        _FakeAIProvider("DROP DATABASE postgres;"),
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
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
        bad_resp = await ac.post(
            f"/api/v1/projects/{project_id}/ai/schema",
            json={"prompt": "wipe everything"},
            headers=_auth_headers(user_id),
        )
        assert bad_resp.status_code == 400
        assert bad_resp.json()["error"]["code"] == "UNSAFE_GENERATED_SQL"

        # 2) Valid DDL returned cleanly
        app.dependency_overrides[get_ai_service] = lambda: AIService(
            mock_db_pool,
            ProjectService(mock_db_pool),
            _FakeAIProvider("```sql\nCREATE TABLE posts (id SERIAL PRIMARY KEY, title TEXT);\n```"),
        )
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
        ok_resp = await ac.post(
            f"/api/v1/projects/{project_id}/ai/schema",
            json={"prompt": "a blog posts table"},
            headers=_auth_headers(user_id),
        )
        assert ok_resp.status_code == 200
        assert "CREATE TABLE posts" in ok_resp.json()["sql"]
        assert ok_resp.json()["applied"] is False


@pytest.mark.asyncio
async def test_ai_optimize_runs_explain_and_returns_recommendations(
    mock_db_pool: MagicMock,
    mock_db_conn: MagicMock,
    mock_redis: AsyncMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    now = datetime.now(UTC)

    app = create_app()
    app.state.db_pool = mock_db_pool
    app.state.redis = mock_redis
    app.dependency_overrides[get_ai_service] = lambda: AIService(
        mock_db_pool,
        ProjectService(mock_db_pool),
        _FakeAIProvider("Add an index on todos(done)."),
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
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
        mock_db_conn.fetchval = AsyncMock(return_value='[{"Plan": {"Node Type": "Seq Scan"}}]')

        resp = await ac.post(
            f"/api/v1/projects/{project_id}/ai/optimize",
            json={"sql": "SELECT * FROM todos WHERE done = false"},
            headers=_auth_headers(user_id),
        )
        assert resp.status_code == 200
        assert resp.json()["explain_plan"][0]["Plan"]["Node Type"] == "Seq Scan"
        assert "index" in resp.json()["recommendations"].lower()
