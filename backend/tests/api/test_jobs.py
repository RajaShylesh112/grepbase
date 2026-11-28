from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.core.security import create_access_token
from app.services.job_service import JOBS_QUEUE_KEY, JobService
from app.services.project_service import ProjectService


def _auth_headers(user_id: UUID) -> dict[str, str]:
    token = create_access_token(user_id, get_settings())
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_enqueue_job_pushes_to_redis_and_returns_201(
    client: AsyncClient,
    mock_db_conn: MagicMock,
    mock_redis: AsyncMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    job_id = uuid4()
    now = datetime.now(UTC)
    mock_redis.lpush = AsyncMock(return_value=1)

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
            {
                "id": job_id,
                "project_id": project_id,
                "job_type": "noop",
                "payload": {"hello": "world"},
                "status": "pending",
                "attempts": 0,
                "max_attempts": 3,
                "last_error": None,
                "result": None,
                "created_at": now,
                "updated_at": now,
            },
        ]
    )

    resp = await client.post(
        f"/api/v1/projects/{project_id}/jobs",
        json={"job_type": "noop", "payload": {"hello": "world"}},
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "pending"
    mock_redis.lpush.assert_awaited_once_with(JOBS_QUEUE_KEY, str(job_id))


@pytest.mark.asyncio
async def test_process_job_retries_on_failure(
    mock_db_pool: MagicMock,
    mock_db_conn: MagicMock,
    mock_redis: AsyncMock,
) -> None:
    project_id = uuid4()
    job_id = uuid4()
    now = datetime.now(UTC)
    mock_redis.lpush = AsyncMock(return_value=1)

    mock_db_conn.fetchrow = AsyncMock(
        side_effect=[
            {
                "id": job_id,
                "project_id": project_id,
                "job_type": "unknown_type",
                "payload": {},
                "status": "running",
                "attempts": 1,
                "max_attempts": 3,
                "last_error": None,
                "result": None,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": job_id,
                "project_id": project_id,
                "job_type": "unknown_type",
                "payload": {},
                "status": "pending",
                "attempts": 1,
                "max_attempts": 3,
                "last_error": "Unsupported job_type 'unknown_type'.",
                "result": None,
                "created_at": now,
                "updated_at": now,
            },
        ]
    )

    svc = JobService(mock_db_pool, ProjectService(mock_db_pool), mock_redis)
    result = await svc.process_job(job_id)
    assert result is not None
    assert result.status == "pending"
    assert result.attempts == 1
    mock_redis.lpush.assert_awaited_once_with(JOBS_QUEUE_KEY, str(job_id))


@pytest.mark.asyncio
async def test_create_cron_returns_201(
    client: AsyncClient,
    mock_db_conn: MagicMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    cron_id = uuid4()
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
            {
                "id": cron_id,
                "project_id": project_id,
                "name": "nightly_cleanup",
                "schedule": "0 2 * * *",
                "job_type": "noop",
                "payload": {},
                "enabled": True,
                "created_at": now,
            },
        ]
    )

    resp = await client.post(
        f"/api/v1/projects/{project_id}/cron",
        json={"name": "nightly_cleanup", "schedule": "0 2 * * *", "job_type": "noop"},
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 201
    assert resp.json()["schedule"] == "0 2 * * *"
