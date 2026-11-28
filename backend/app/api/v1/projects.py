from __future__ import annotations

from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, status

from app.api.v1.auth import get_current_user
from app.core.db import get_db_pool
from app.models.auth import UserResponse
from app.models.projects import (
    ProjectCreate,
    ProjectResponse,
    SqlExecuteRequest,
    SqlExecuteResponse,
)
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])


def get_project_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
) -> ProjectService:
    """Provide a ProjectService instance."""
    return ProjectService(pool)


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    """Create a new project and provision its PostgreSQL schema."""
    return await service.create_project(current_user.id, payload)


@router.get("", response_model=list[ProjectResponse])
async def list_projects(
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[ProjectService, Depends(get_project_service)],
) -> list[ProjectResponse]:
    """List projects owned by the authenticated user."""
    return await service.list_projects(current_user.id)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    """Fetch a single owned project."""
    return await service.get_owned_project(project_id, current_user.id)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[ProjectService, Depends(get_project_service)],
) -> None:
    """Delete a project and drop its PostgreSQL schema."""
    await service.delete_project(project_id, current_user.id)


@router.post("/{project_id}/sql", response_model=SqlExecuteResponse)
async def execute_sql(
    project_id: UUID,
    payload: SqlExecuteRequest,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[ProjectService, Depends(get_project_service)],
) -> SqlExecuteResponse:
    """Execute SQL statements scoped to the project's schema."""
    return await service.execute_sql(project_id, current_user.id, payload.sql)
