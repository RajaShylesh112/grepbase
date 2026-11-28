from __future__ import annotations

from typing import Annotated
from uuid import UUID

import asyncpg
import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, status

from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.db import get_db_pool, get_redis
from app.models.auth import UserResponse
from app.models.jobs import CronCreate, CronResponse, JobCreate, JobResponse
from app.services.job_service import JobService
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects/{project_id}", tags=["jobs"])


def get_job_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    redis_client: Annotated[aioredis.Redis, Depends(get_redis)],
) -> JobService:
    """Provide a JobService instance."""
    return JobService(pool, project_service, redis_client)


@router.post("/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def enqueue_job(
    project_id: UUID,
    payload: JobCreate,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[JobService, Depends(get_job_service)],
) -> JobResponse:
    """Enqueue a background job."""
    return await service.enqueue_job(project_id, current_user.id, payload)


@router.get("/jobs", response_model=list[JobResponse])
async def list_jobs(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[JobService, Depends(get_job_service)],
) -> list[JobResponse]:
    """List background jobs for a project."""
    return await service.list_jobs(project_id, current_user.id)


@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(
    project_id: UUID,
    job_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[JobService, Depends(get_job_service)],
) -> JobResponse:
    """Fetch a single background job by ID."""
    return await service.get_job(project_id, job_id, current_user.id)


@router.post("/cron", response_model=CronResponse, status_code=status.HTTP_201_CREATED)
async def create_cron(
    project_id: UUID,
    payload: CronCreate,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[JobService, Depends(get_job_service)],
) -> CronResponse:
    """Create a scheduled cron job."""
    return await service.create_cron(project_id, current_user.id, payload)


@router.get("/cron", response_model=list[CronResponse])
async def list_crons(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[JobService, Depends(get_job_service)],
) -> list[CronResponse]:
    """List scheduled cron jobs for a project."""
    return await service.list_crons(project_id, current_user.id)


@router.delete("/cron/{cron_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cron(
    project_id: UUID,
    cron_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[JobService, Depends(get_job_service)],
) -> None:
    """Delete a scheduled cron job."""
    await service.delete_cron(project_id, cron_id, current_user.id)
