from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, Query, status

from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.db import get_db_pool
from app.models.auth import UserResponse
from app.models.rest import RestListResponse, TableMetadata
from app.services.project_service import ProjectService
from app.services.rest_service import RestService

router = APIRouter(prefix="/projects/{project_id}", tags=["auto-rest"])


def get_rest_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> RestService:
    """Provide a RestService instance."""
    return RestService(pool, project_service)


@router.get("/tables", response_model=list[TableMetadata])
async def list_tables(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RestService, Depends(get_rest_service)],
) -> list[TableMetadata]:
    """List tables and column metadata in the project's schema."""
    return await service.list_tables(project_id, current_user.id)


@router.get("/rest/{table}", response_model=RestListResponse)
async def list_rows(
    project_id: UUID,
    table: str,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RestService, Depends(get_rest_service)],
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RestListResponse:
    """List rows in a dynamic tenant table."""
    return await service.list_rows(
        project_id,
        current_user.id,
        table,
        limit=limit,
        offset=offset,
    )


@router.post("/rest/{table}", status_code=status.HTTP_201_CREATED)
async def insert_row(
    project_id: UUID,
    table: str,
    payload: dict[str, Any],
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RestService, Depends(get_rest_service)],
) -> dict[str, Any]:
    """Insert a row into a dynamic tenant table."""
    return await service.insert_row(project_id, current_user.id, table, payload)


@router.patch("/rest/{table}/{row_id}")
async def update_row(
    project_id: UUID,
    table: str,
    row_id: str,
    payload: dict[str, Any],
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RestService, Depends(get_rest_service)],
) -> dict[str, Any]:
    """Update a row in a dynamic tenant table by primary key."""
    return await service.update_row(project_id, current_user.id, table, row_id, payload)


@router.delete("/rest/{table}/{row_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_row(
    project_id: UUID,
    table: str,
    row_id: str,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RestService, Depends(get_rest_service)],
) -> None:
    """Delete a row in a dynamic tenant table by primary key."""
    await service.delete_row(project_id, current_user.id, table, row_id)
