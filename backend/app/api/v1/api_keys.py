from __future__ import annotations

from typing import Annotated
from uuid import UUID

import asyncpg
import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Header, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.config import Settings, get_settings
from app.core.db import get_db_pool, get_redis
from app.core.exceptions import AuthenticationError
from app.core.security import decode_token
from app.models.api_keys import ApiKeyCreatedResponse, ApiKeyResponse, ProjectAuthContext
from app.models.auth import UserResponse
from app.services.api_key_service import ApiKeyService
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects/{project_id}/keys", tags=["api-keys"])
_bearer_scheme = HTTPBearer(auto_error=False)


def get_api_key_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    redis_client: Annotated[aioredis.Redis, Depends(get_redis)],
) -> ApiKeyService:
    """Provide an ApiKeyService instance."""
    return ApiKeyService(pool, project_service, redis_client)


async def get_project_context(
    project_id: UUID,
    settings: Annotated[Settings, Depends(get_settings)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    api_key_service: Annotated[ApiKeyService, Depends(get_api_key_service)],
    apikey: Annotated[str | None, Header()] = None,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)] = None,
) -> ProjectAuthContext:
    """Resolve tenant auth context from either an `apikey` header (+ optional JWT) or owner JWT."""
    user_id: UUID | None = None
    if credentials is not None and credentials.scheme.lower() == "bearer":
        user_id = decode_token(credentials.credentials, settings, expected_type="access")

    if apikey is not None:
        role, schema_name = await api_key_service.resolve_api_key(apikey, project_id)
        return ProjectAuthContext(
            project_id=project_id,
            schema_name=schema_name,
            role=role,
            user_id=user_id,
            bypass_rls=(role == "service_role"),
        )

    if user_id is not None:
        project = await project_service.get_owned_project(project_id, user_id)
        return ProjectAuthContext(
            project_id=project_id,
            schema_name=project.schema_name,
            role="owner",
            user_id=user_id,
            bypass_rls=True,
        )

    raise AuthenticationError("Missing apikey header or bearer token.")


@router.get("", response_model=list[ApiKeyResponse])
async def list_api_keys(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[ApiKeyService, Depends(get_api_key_service)],
) -> list[ApiKeyResponse]:
    """List API key metadata for an owned project."""
    return await service.list_keys(project_id, current_user.id)


@router.post("/{key_id}/rotate", response_model=ApiKeyCreatedResponse)
async def rotate_api_key(
    project_id: UUID,
    key_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[ApiKeyService, Depends(get_api_key_service)],
) -> ApiKeyCreatedResponse:
    """Rotate an API key and return the new plaintext key once."""
    return await service.rotate_key(project_id, key_id, current_user.id)


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    project_id: UUID,
    key_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[ApiKeyService, Depends(get_api_key_service)],
) -> None:
    """Revoke an active API key."""
    await service.revoke_key(project_id, key_id, current_user.id)
