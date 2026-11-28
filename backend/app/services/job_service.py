from __future__ import annotations

import json
from typing import Any
from uuid import UUID

import asyncpg
import httpx
import redis.asyncio as aioredis

from app.core.exceptions import ConflictError, NotFoundError
from app.models.jobs import CronCreate, CronResponse, JobCreate, JobResponse
from app.services.project_service import ProjectService

JOBS_QUEUE_KEY = "grepbase:jobs:queue"


def _parse_job_row(row: Any) -> JobResponse:
    item = dict(row)
    for field in ("payload", "result"):
        if isinstance(item.get(field), str):
            item[field] = json.loads(item[field])
    return JobResponse.model_validate(item)


def _parse_cron_row(row: Any) -> CronResponse:
    item = dict(row)
    if isinstance(item.get("payload"), str):
        item["payload"] = json.loads(item["payload"])
    return CronResponse.model_validate(item)


class JobService:
    """Service managing Redis-backed background jobs and scheduled cron definitions."""

    def __init__(
        self,
        pool: asyncpg.Pool,
        project_service: ProjectService,
        redis_client: aioredis.Redis,
    ) -> None:
        self._pool = pool
        self._project_service = project_service
        self._redis = redis_client

    async def enqueue_job(
        self,
        project_id: UUID,
        owner_id: UUID,
        payload: JobCreate,
    ) -> JobResponse:
        """Persist a pending job and push its ID onto the Redis queue."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO public.jobs (project_id, job_type, payload, max_attempts)
                VALUES ($1, $2, $3::jsonb, $4)
                RETURNING id, project_id, job_type, payload, status, attempts, max_attempts,
                          last_error, result, created_at, updated_at
                """,
                project_id,
                payload.job_type,
                json.dumps(payload.payload),
                payload.max_attempts,
            )
        job = _parse_job_row(row)
        await self._redis.lpush(JOBS_QUEUE_KEY, str(job.id))
        return job

    async def list_jobs(self, project_id: UUID, owner_id: UUID) -> list[JobResponse]:
        """List recent background jobs for an owned project."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, project_id, job_type, payload, status, attempts, max_attempts,
                       last_error, result, created_at, updated_at
                FROM public.jobs
                WHERE project_id = $1
                ORDER BY created_at DESC
                LIMIT 100
                """,
                project_id,
            )
        return [_parse_job_row(r) for r in rows]

    async def get_job(self, project_id: UUID, job_id: UUID, owner_id: UUID) -> JobResponse:
        """Fetch a single job by ID."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT id, project_id, job_type, payload, status, attempts, max_attempts,
                       last_error, result, created_at, updated_at
                FROM public.jobs
                WHERE id = $1 AND project_id = $2
                """,
                job_id,
                project_id,
            )
        if row is None:
            raise NotFoundError(f"Job '{job_id}' not found.", code="JOB_NOT_FOUND")
        return _parse_job_row(row)

    async def process_job(self, job_id: UUID) -> JobResponse | None:
        """Execute a queued job with retry tracking."""
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                UPDATE public.jobs
                SET status = 'running', attempts = attempts + 1, updated_at = now()
                WHERE id = $1
                RETURNING id, project_id, job_type, payload, status, attempts, max_attempts,
                          last_error, result, created_at, updated_at
                """,
                job_id,
            )
        if row is None:
            return None
        job = _parse_job_row(row)

        try:
            result = await self._execute_handler(job.job_type, job.payload)
            async with self._pool.acquire() as conn:
                done_row = await conn.fetchrow(
                    """
                    UPDATE public.jobs
                    SET status = 'completed', result = $2::jsonb, last_error = NULL, updated_at = now()
                    WHERE id = $1
                    RETURNING id, project_id, job_type, payload, status, attempts, max_attempts,
                              last_error, result, created_at, updated_at
                    """,
                    job.id,
                    json.dumps(result),
                )
            return _parse_job_row(done_row)
        except Exception as exc:  # noqa: BLE001
            next_status = "failed" if job.attempts >= job.max_attempts else "pending"
            async with self._pool.acquire() as conn:
                err_row = await conn.fetchrow(
                    """
                    UPDATE public.jobs
                    SET status = $2, last_error = $3, updated_at = now()
                    WHERE id = $1
                    RETURNING id, project_id, job_type, payload, status, attempts, max_attempts,
                              last_error, result, created_at, updated_at
                    """,
                    job.id,
                    next_status,
                    str(exc),
                )
            if next_status == "pending":
                await self._redis.lpush(JOBS_QUEUE_KEY, str(job.id))
            return _parse_job_row(err_row)

    async def _execute_handler(self, job_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        if job_type == "noop":
            return {"ok": True, "echo": payload}
        if job_type == "http_webhook":
            url = str(payload["url"])
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(url, json=payload.get("body", {}))
                resp.raise_for_status()
                return {"status_code": resp.status_code}
        raise ValueError(f"Unsupported job_type '{job_type}'.")

    async def create_cron(
        self,
        project_id: UUID,
        owner_id: UUID,
        payload: CronCreate,
    ) -> CronResponse:
        """Create a scheduled cron job."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            try:
                row = await conn.fetchrow(
                    """
                    INSERT INTO public.cron_jobs (project_id, name, schedule, job_type, payload, enabled)
                    VALUES ($1, $2, $3, $4, $5::jsonb, $6)
                    RETURNING id, project_id, name, schedule, job_type, payload, enabled, created_at
                    """,
                    project_id,
                    payload.name,
                    payload.schedule,
                    payload.job_type,
                    json.dumps(payload.payload),
                    payload.enabled,
                )
            except asyncpg.UniqueViolationError as exc:
                raise ConflictError(
                    f"Cron '{payload.name}' already exists.",
                    code="CRON_ALREADY_EXISTS",
                ) from exc
        return _parse_cron_row(row)

    async def list_crons(self, project_id: UUID, owner_id: UUID) -> list[CronResponse]:
        """List scheduled cron jobs for an owned project."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, project_id, name, schedule, job_type, payload, enabled, created_at
                FROM public.cron_jobs
                WHERE project_id = $1
                ORDER BY created_at DESC
                """,
                project_id,
            )
        return [_parse_cron_row(r) for r in rows]

    async def delete_cron(self, project_id: UUID, cron_id: UUID, owner_id: UUID) -> None:
        """Delete a scheduled cron job."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            deleted = await conn.fetchval(
                "DELETE FROM public.cron_jobs WHERE id = $1 AND project_id = $2 RETURNING id",
                cron_id,
                project_id,
            )
        if deleted is None:
            raise NotFoundError(f"Cron '{cron_id}' not found.", code="CRON_NOT_FOUND")
