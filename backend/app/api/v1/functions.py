from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, status

from app.api.v1.api_keys import get_project_context
from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.db import get_db_pool
from app.models.api_keys import ProjectAuthContext
from app.models.auth import UserResponse
from app.models.functions import (
    FunctionDeploy,
    FunctionInvokeResponse,
    FunctionResponse,
    SecretMetadataResponse,
    SecretSetRequest,
)
from app.services.function_service import FunctionService
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects/{project_id}/functions", tags=["functions"])


def get_function_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> FunctionService:
    """Provide a FunctionService instance."""
    return FunctionService(pool, project_service)


@router.post("", response_model=FunctionResponse, status_code=status.HTTP_201_CREATED)
async def deploy_function(
    project_id: UUID,
    payload: FunctionDeploy,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[FunctionService, Depends(get_function_service)],
) -> FunctionResponse:
    """Deploy or update a Python serverless function."""
    return await service.deploy_function(project_id, current_user.id, payload)


@router.get("", response_model=list[FunctionResponse])
async def list_functions(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[FunctionService, Depends(get_function_service)],
) -> list[FunctionResponse]:
    """List deployed functions for a project."""
    return await service.list_functions(project_id, current_user.id)


@router.put("/secrets", response_model=list[SecretMetadataResponse])
async def set_secrets(
    project_id: UUID,
    payload: SecretSetRequest,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[FunctionService, Depends(get_function_service)],
) -> list[SecretMetadataResponse]:
    """Set project function environment secrets."""
    return await service.set_secrets(project_id, current_user.id, payload.secrets)


@router.get("/secrets", response_model=list[SecretMetadataResponse])
async def list_secrets(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[FunctionService, Depends(get_function_service)],
) -> list[SecretMetadataResponse]:
    """List secret key names without exposing values."""
    return await service.list_secrets(project_id, current_user.id)


@router.delete("/{name}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_function(
    project_id: UUID,
    name: str,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[FunctionService, Depends(get_function_service)],
) -> None:
    """Delete a deployed function."""
    await service.delete_function(project_id, current_user.id, name)


@router.post("/{name}/invoke", response_model=FunctionInvokeResponse)
async def invoke_function(
    project_id: UUID,
    name: str,
    _auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[FunctionService, Depends(get_function_service)],
    payload: dict[str, Any] | None = None,
) -> FunctionInvokeResponse:
    """Invoke a deployed Python function with a JSON event payload."""
    return await service.invoke_function(project_id, name, payload or {})
