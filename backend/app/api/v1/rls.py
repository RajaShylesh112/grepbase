from __future__ import annotations

from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, status

from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.db import get_db_pool
from app.models.auth import UserResponse
from app.models.rls import (
    RlsPolicyCreate,
    RlsPolicyResponse,
    RlsToggleRequest,
    RlsToggleResponse,
)
from app.services.project_service import ProjectService
from app.services.rls_service import RlsService

router = APIRouter(prefix="/projects/{project_id}/tables/{table}", tags=["rls"])


def get_rls_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> RlsService:
    """Provide an RlsService instance."""
    return RlsService(pool, project_service)


@router.post("/rls", response_model=RlsToggleResponse)
async def toggle_rls(
    project_id: UUID,
    table: str,
    payload: RlsToggleRequest,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RlsService, Depends(get_rls_service)],
) -> RlsToggleResponse:
    """Enable or disable Row-Level Security on a tenant table."""
    return await service.toggle_rls(project_id, current_user.id, table, enabled=payload.enabled)


@router.get("/policies", response_model=list[RlsPolicyResponse])
async def list_policies(
    project_id: UUID,
    table: str,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RlsService, Depends(get_rls_service)],
) -> list[RlsPolicyResponse]:
    """List RLS policies for a tenant table."""
    return await service.list_policies(project_id, current_user.id, table)


@router.post("/policies", response_model=RlsPolicyResponse, status_code=status.HTTP_201_CREATED)
async def create_policy(
    project_id: UUID,
    table: str,
    payload: RlsPolicyCreate,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RlsService, Depends(get_rls_service)],
) -> RlsPolicyResponse:
    """Create a PostgreSQL RLS policy on a tenant table."""
    return await service.create_policy(project_id, current_user.id, table, payload)


@router.delete("/policies/{policy_name}", status_code=status.HTTP_204_NO_CONTENT)
async def drop_policy(
    project_id: UUID,
    table: str,
    policy_name: str,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[RlsService, Depends(get_rls_service)],
) -> None:
    """Drop an RLS policy from a tenant table."""
    await service.drop_policy(project_id, current_user.id, table, policy_name)
