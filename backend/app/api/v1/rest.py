from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, Query, Request, status

from app.api.v1.api_keys import get_project_context
from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.db import get_db_pool
from app.models.api_keys import ProjectAuthContext
from app.models.auth import UserResponse
from app.models.rest import RestListResponse, TableMetadata
from app.services.project_service import ProjectService
from app.services.rest_service import RestService

router = APIRouter(prefix="/projects/{project_id}", tags=["auto-rest"])
_RESERVED_QUERY_PARAMS = {"limit", "offset", "select", "order"}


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
    table: str,
    request: Request,
    auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[RestService, Depends(get_rest_service)],
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    select: Annotated[str | None, Query()] = None,
    order: Annotated[str | None, Query()] = None,
) -> RestListResponse:
    """List rows in a dynamic tenant table with filtering, sorting, and projection."""
    filters = {
        key: value
        for key, value in request.query_params.items()
        if key not in _RESERVED_QUERY_PARAMS
    }
    return await service.list_rows(
        auth_ctx,
        table,
        limit=limit,
        offset=offset,
        select=select,
        order=order,
        filters=filters,
    )


@router.post("/rest/{table}", status_code=status.HTTP_201_CREATED)
async def insert_row(
    table: str,
    payload: dict[str, Any],
    auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[RestService, Depends(get_rest_service)],
) -> dict[str, Any]:
    """Insert a row into a dynamic tenant table."""
    return await service.insert_row(auth_ctx, table, payload)


@router.patch("/rest/{table}/{row_id}")
async def update_row(
    table: str,
    row_id: str,
    payload: dict[str, Any],
    auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[RestService, Depends(get_rest_service)],
) -> dict[str, Any]:
    """Update a row in a dynamic tenant table by primary key."""
    return await service.update_row(auth_ctx, table, row_id, payload)


@router.delete("/rest/{table}/{row_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_row(
    table: str,
    row_id: str,
    auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[RestService, Depends(get_rest_service)],
) -> None:
    """Delete a row in a dynamic tenant table by primary key."""
    await service.delete_row(auth_ctx, table, row_id)


@router.post("/rpc/{fn_name}")
async def call_rpc(
    fn_name: str,
    auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[RestService, Depends(get_rest_service)],
    payload: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Invoke a PostgreSQL function inside the project's schema."""
    return await service.call_rpc(auth_ctx, fn_name, payload or {})
