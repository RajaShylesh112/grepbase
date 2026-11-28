from __future__ import annotations

import asyncio
import json
import re
from typing import Any
from uuid import UUID

import asyncpg
from fastapi import WebSocket
from pydantic import BaseModel

from app.core.exceptions import BadRequestError, NotFoundError
from app.services.project_service import ProjectService, validate_schema_name

_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}$")


class RealtimeToggleRequest(BaseModel):
    enabled: bool


class RealtimeToggleResponse(BaseModel):
    table: str
    realtime_enabled: bool


class RealtimeManager:
    """In-memory WebSocket subscription hub for postgres_changes and broadcast channels."""

    def __init__(self) -> None:
        self._table_subs: dict[tuple[UUID, str], set[WebSocket]] = {}
        self._channel_subs: dict[tuple[UUID, str], set[WebSocket]] = {}

    def subscribe_table(self, ws: WebSocket, project_id: UUID, table: str) -> None:
        self._table_subs.setdefault((project_id, table), set()).add(ws)

    def subscribe_channel(self, ws: WebSocket, project_id: UUID, channel: str) -> None:
        self._channel_subs.setdefault((project_id, channel), set()).add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        for subs in self._table_subs.values():
            subs.discard(ws)
        for subs in self._channel_subs.values():
            subs.discard(ws)

    async def dispatch_pg_notification(self, raw_payload: str) -> None:
        """Parse a pg_notify JSON payload and send to matching table subscribers."""
        try:
            data: dict[str, Any] = json.loads(raw_payload)
        except json.JSONDecodeError:
            return

        schema = str(data.get("schema", ""))
        table = str(data.get("table", ""))
        if not schema.startswith("project_") or not table:
            return

        try:
            project_id = UUID(schema.removeprefix("project_"))
        except ValueError:
            return

        subscribers = list(self._table_subs.get((project_id, table), ()))
        if not subscribers:
            return

        message = {
            "type": "postgres_changes",
            "event": data.get("event"),
            "table": table,
            "record": data.get("record"),
        }
        await self._send_to_many(subscribers, message)

    async def broadcast(
        self,
        sender: WebSocket,
        project_id: UUID,
        channel: str,
        event: str,
        payload: Any,
    ) -> None:
        """Send an ephemeral broadcast event to all other subscribers on the channel."""
        subscribers = [
            ws for ws in self._channel_subs.get((project_id, channel), ()) if ws is not sender
        ]
        if not subscribers:
            return

        message = {
            "type": "broadcast",
            "channel": channel,
            "event": event,
            "payload": payload,
        }
        await self._send_to_many(subscribers, message)

    async def _send_to_many(self, sockets: list[WebSocket], message: dict[str, Any]) -> None:
        results = await asyncio.gather(
            *(ws.send_json(message) for ws in sockets),
            return_exceptions=True,
        )
        for ws, res in zip(sockets, results, strict=False):
            if isinstance(res, Exception):
                self.disconnect(ws)


class RealtimeService:
    """Service managing PostgreSQL NOTIFY triggers for tenant table CDC."""

    def __init__(self, pool: asyncpg.Pool, project_service: ProjectService) -> None:
        self._pool = pool
        self._project_service = project_service

    async def toggle_realtime(
        self,
        project_id: UUID,
        owner_id: UUID,
        table_name: str,
        *,
        enabled: bool,
    ) -> RealtimeToggleResponse:
        """Attach or remove the pg_notify trigger on a tenant table."""
        if not _IDENTIFIER_RE.match(table_name):
            raise BadRequestError(f"Invalid table name '{table_name}'.", code="INVALID_IDENTIFIER")

        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            exists = await conn.fetchval(
                """
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = $1 AND table_name = $2
                """,
                schema_name,
                table_name,
            )
            if not exists:
                raise NotFoundError(f"Table '{table_name}' not found.", code="TABLE_NOT_FOUND")

            if enabled:
                await conn.execute(
                    f"""
                    CREATE OR REPLACE FUNCTION "{schema_name}"._grepbase_notify_realtime()
                    RETURNS trigger AS $$
                    DECLARE
                        payload text;
                    BEGIN
                        payload := json_build_object(
                            'schema', TG_TABLE_SCHEMA,
                            'table', TG_TABLE_NAME,
                            'event', TG_OP,
                            'record', CASE
                                WHEN TG_OP = 'DELETE' THEN row_to_json(OLD)
                                ELSE row_to_json(NEW)
                            END
                        )::text;
                        PERFORM pg_notify('grepbase_realtime', payload);
                        RETURN COALESCE(NEW, OLD);
                    END;
                    $$ LANGUAGE plpgsql;
                    """
                )
                await conn.execute(
                    f'DROP TRIGGER IF EXISTS _grepbase_realtime_trg ON "{schema_name}"."{table_name}"'
                )
                await conn.execute(
                    f"""
                    CREATE TRIGGER _grepbase_realtime_trg
                    AFTER INSERT OR UPDATE OR DELETE ON "{schema_name}"."{table_name}"
                    FOR EACH ROW
                    EXECUTE FUNCTION "{schema_name}"._grepbase_notify_realtime();
                    """
                )
            else:
                await conn.execute(
                    f'DROP TRIGGER IF EXISTS _grepbase_realtime_trg ON "{schema_name}"."{table_name}"'
                )

        return RealtimeToggleResponse(table=table_name, realtime_enabled=enabled)
