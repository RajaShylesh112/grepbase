from __future__ import annotations

from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, Query

from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.db import get_db_pool
from app.models.auth import UserResponse
from app.models.logs import ActivityLogResponse
from app.services.log_service import LogService
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects/{project_id}/logs", tags=["logs"])


def get_log_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> LogService:
    """Provide a LogService instance."""
    return LogService(pool, project_service)


@router.get("", response_model=list[ActivityLogResponse])
async def list_logs(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[LogService, Depends(get_log_service)],
    category: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[ActivityLogResponse]:
    """List recent project activity logs with optional category filter."""
    return await service.list_logs(project_id, current_user.id, category=category, limit=limit)
