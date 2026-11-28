from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

import asyncpg
import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status

from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.config import Settings, get_settings
from app.core.db import get_db_pool
from app.core.exceptions import GrepBaseError
from app.core.security import decode_token
from app.models.auth import UserResponse
from app.services.api_key_service import ApiKeyService
from app.services.project_service import ProjectService
from app.services.realtime_service import (
    RealtimeManager,
    RealtimeService,
    RealtimeToggleRequest,
    RealtimeToggleResponse,
)

router = APIRouter(prefix="/projects/{project_id}", tags=["realtime"])


def get_realtime_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> RealtimeService:
    """Provide a RealtimeService instance."""
    return RealtimeService(pool, project_service)


@router.post("/tables/{table}/realtime", response_model=RealtimeToggleResponse)
async def toggle_realtime(
    project_id: UUID,
    table: str,
    payload: RealtimeToggleRequest,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RealtimeService, Depends(get_realtime_service)],
) -> RealtimeToggleResponse:
    """Enable or disable PostgreSQL CDC notifications on a tenant table."""
    return await service.toggle_realtime(
        project_id,
        current_user.id,
        table,
        enabled=payload.enabled,
    )


@router.websocket("/realtime")
async def realtime_websocket(
    websocket: WebSocket,
    project_id: UUID,
) -> None:
    """WebSocket endpoint for postgres_changes subscriptions and channel broadcasts."""
    app = websocket.app
    settings: Settings = get_settings()
    pool: asyncpg.Pool = app.state.db_pool
    redis_client: aioredis.Redis = app.state.redis
    project_service = ProjectService(pool)
    api_key_service = ApiKeyService(pool, project_service, redis_client)

    apikey = websocket.query_params.get("apikey") or websocket.headers.get("apikey")
    token = websocket.query_params.get("token")

    try:
        if apikey:
            await api_key_service.resolve_api_key(apikey, project_id)
        elif token:
            user_id = decode_token(token, settings, expected_type="access")
            await project_service.get_owned_project(project_id, user_id)
        else:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except GrepBaseError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    manager: RealtimeManager = app.state.realtime_manager
    await websocket.accept()
    try:
        while True:
            msg: dict[str, Any] = await websocket.receive_json()
            msg_type = msg.get("type")
            if msg_type == "subscribe" and isinstance(msg.get("table"), str):
                manager.subscribe_table(websocket, project_id, msg["table"])
                await websocket.send_json({"type": "subscribed", "table": msg["table"]})
            elif msg_type == "subscribe_channel" and isinstance(msg.get("channel"), str):
                manager.subscribe_channel(websocket, project_id, msg["channel"])
                await websocket.send_json(
                    {"type": "subscribed_channel", "channel": msg["channel"]}
                )
            elif msg_type == "broadcast" and isinstance(msg.get("channel"), str):
                await manager.broadcast(
                    websocket,
                    project_id,
                    msg["channel"],
                    str(msg.get("event", "message")),
                    msg.get("payload"),
                )
            elif msg_type == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(websocket)
