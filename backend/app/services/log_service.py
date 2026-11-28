from __future__ import annotations

import json
from typing import Any
from uuid import UUID

import asyncpg

from app.models.logs import ActivityLogResponse
from app.services.project_service import ProjectService


class LogService:
    """Service recording and querying unified project activity logs."""

    def __init__(self, pool: asyncpg.Pool, project_service: ProjectService) -> None:
        self._pool = pool
        self._project_service = project_service

    async def record(
        self,
        project_id: UUID,
        category: str,
        status: str,
        message: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Persist an activity log entry."""
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO public.activity_logs (project_id, category, status, message, metadata)
                VALUES ($1, $2, $3, $4, $5::jsonb)
                """,
                project_id,
                category,
                status,
                message,
                json.dumps(metadata or {}),
            )

    async def list_logs(
        self,
        project_id: UUID,
        owner_id: UUID,
        *,
        category: str | None = None,
        limit: int = 50,
    ) -> list[ActivityLogResponse]:
        """List recent activity logs for an owned project, optionally filtered by category."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            if category:
                rows = await conn.fetch(
                    """
                    SELECT id, project_id, category, status, message, metadata, created_at
                    FROM public.activity_logs
                    WHERE project_id = $1 AND category = $2
                    ORDER BY created_at DESC
                    LIMIT $3
                    """,
                    project_id,
                    category,
                    limit,
                )
            else:
                rows = await conn.fetch(
                    """
                    SELECT id, project_id, category, status, message, metadata, created_at
                    FROM public.activity_logs
                    WHERE project_id = $1
                    ORDER BY created_at DESC
                    LIMIT $2
                    """,
                    project_id,
                    limit,
                )
        results: list[ActivityLogResponse] = []
        for row in rows:
            item = dict(row)
            if isinstance(item.get("metadata"), str):
                item["metadata"] = json.loads(item["metadata"])
            results.append(ActivityLogResponse.model_validate(item))
        return results
