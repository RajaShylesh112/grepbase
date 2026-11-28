from __future__ import annotations

import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

from app.core.config import get_settings
from app.core.security import create_access_token
from app.main import create_app
from app.services.realtime_service import RealtimeManager


def _auth_headers(user_id: UUID) -> dict[str, str]:
    token = create_access_token(user_id, get_settings())
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_toggle_realtime_creates_trigger(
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
        ]
    )
    mock_db_conn.fetchval = AsyncMock(return_value=1)
    mock_db_conn.execute = AsyncMock(return_value="CREATE TRIGGER")

    resp = await client.post(
        f"/api/v1/projects/{project_id}/tables/todos/realtime",
        json={"enabled": True},
        headers=_auth_headers(user_id),
    )
    assert resp.status_code == 200
    assert resp.json() == {"table": "todos", "realtime_enabled": True}
    executed = [str(c.args[0]) for c in mock_db_conn.execute.call_args_list]
    assert any("CREATE TRIGGER _grepbase_realtime_trg" in sql for sql in executed)


@pytest.mark.asyncio
async def test_realtime_manager_dispatches_pg_notify_to_subscriber() -> None:
    manager = RealtimeManager()
    project_id = uuid4()
    ws = AsyncMock()
    manager.subscribe_table(ws, project_id, "todos")

    payload = json.dumps(
        {
            "schema": f"project_{project_id.hex}",
            "table": "todos",
            "event": "INSERT",
            "record": {"id": 1, "title": "Live row"},
        }
    )
    await manager.dispatch_pg_notification(payload)

    ws.send_json.assert_awaited_once_with(
        {
            "type": "postgres_changes",
            "event": "INSERT",
            "table": "todos",
            "record": {"id": 1, "title": "Live row"},
        }
    )


def test_realtime_websocket_broadcast_between_clients(
    mock_db_pool: MagicMock,
    mock_db_conn: MagicMock,
    mock_redis: AsyncMock,
) -> None:
    project_id = uuid4()
    schema_name = f"project_{project_id.hex}"
    mock_redis.get = AsyncMock(return_value=None)
    mock_redis.setex = AsyncMock(return_value=True)
    mock_db_conn.fetchrow = AsyncMock(
        return_value={"project_id": project_id, "role": "anon", "schema_name": schema_name}
    )

    app = create_app()
    app.state.db_pool = mock_db_pool
    app.state.redis = mock_redis
    app.state.realtime_manager = RealtimeManager()

    sync_client = TestClient(app)
    url = f"/api/v1/projects/{project_id}/realtime?apikey=gb_anon_test"
    with sync_client.websocket_connect(url) as ws1, sync_client.websocket_connect(url) as ws2:
        ws1.send_json({"type": "subscribe_channel", "channel": "room-1"})
        assert ws1.receive_json() == {"type": "subscribed_channel", "channel": "room-1"}

        ws2.send_json({"type": "subscribe_channel", "channel": "room-1"})
        assert ws2.receive_json() == {"type": "subscribed_channel", "channel": "room-1"}

        ws1.send_json(
            {
                "type": "broadcast",
                "channel": "room-1",
                "event": "cursor",
                "payload": {"x": 10, "y": 20},
            }
        )
        received = ws2.receive_json()
        assert received == {
            "type": "broadcast",
            "channel": "room-1",
            "event": "cursor",
            "payload": {"x": 10, "y": 20},
        }
