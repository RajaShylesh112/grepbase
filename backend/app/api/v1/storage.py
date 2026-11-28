from __future__ import annotations

from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, File, Header, Response, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.v1.api_keys import get_api_key_service, get_project_context
from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.config import Settings, get_settings
from app.core.db import get_db_pool
from app.core.exceptions import AuthenticationError
from app.core.security import decode_token
from app.models.api_keys import ProjectAuthContext
from app.models.auth import UserResponse
from app.models.storage import (
    BucketCreate,
    BucketResponse,
    ObjectInfo,
    SignUrlRequest,
    SignUrlResponse,
)
from app.services.api_key_service import ApiKeyService
from app.services.project_service import ProjectService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/projects/{project_id}/storage", tags=["storage"])
_bearer_scheme = HTTPBearer(auto_error=False)


def get_storage_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> StorageService:
    """Provide a StorageService instance."""
    return StorageService(pool, project_service, settings)


@router.post("/buckets", response_model=BucketResponse, status_code=status.HTTP_201_CREATED)
async def create_bucket(
    project_id: UUID,
    payload: BucketCreate,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[StorageService, Depends(get_storage_service)],
) -> BucketResponse:
    """Create a public or private storage bucket."""
    return await service.create_bucket(project_id, current_user.id, payload)


@router.get("/buckets", response_model=list[BucketResponse])
async def list_buckets(
    project_id: UUID,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[StorageService, Depends(get_storage_service)],
) -> list[BucketResponse]:
    """List all storage buckets in a project."""
    return await service.list_buckets(project_id, current_user.id)


@router.delete("/buckets/{bucket}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bucket(
    project_id: UUID,
    bucket: str,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[StorageService, Depends(get_storage_service)],
) -> None:
    """Delete an empty storage bucket."""
    await service.delete_bucket(project_id, current_user.id, bucket)


@router.get("/buckets/{bucket}/objects", response_model=list[ObjectInfo])
async def list_objects(
    project_id: UUID,
    bucket: str,
    _auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[StorageService, Depends(get_storage_service)],
    prefix: str = "",
) -> list[ObjectInfo]:
    """List objects in a bucket."""
    return await service.list_objects(project_id, bucket, prefix=prefix)


@router.post(
    "/buckets/{bucket}/objects/{object_path:path}",
    response_model=ObjectInfo,
    status_code=status.HTTP_201_CREATED,
)
async def upload_object(
    project_id: UUID,
    bucket: str,
    object_path: str,
    _auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[StorageService, Depends(get_storage_service)],
    file: Annotated[UploadFile, File(...)],
) -> ObjectInfo:
    """Upload a file into a bucket."""
    data = await file.read()
    content_type = file.content_type or "application/octet-stream"
    return await service.upload_object(project_id, bucket, object_path, data, content_type)


@router.get("/buckets/{bucket}/objects/{object_path:path}")
async def download_object(
    project_id: UUID,
    bucket: str,
    object_path: str,
    service: Annotated[StorageService, Depends(get_storage_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    api_key_service: Annotated[ApiKeyService, Depends(get_api_key_service)],
    apikey: Annotated[str | None, Header()] = None,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)] = None,
) -> Response:
    """Download an object; public buckets allow unauthenticated access, private buckets require auth."""
    bucket_rec = await service.get_bucket_record(project_id, bucket)
    if not bucket_rec["is_public"]:
        if apikey is not None:
            await api_key_service.resolve_api_key(apikey, project_id)
        elif credentials is not None and credentials.scheme.lower() == "bearer":
            user_id = decode_token(credentials.credentials, settings, expected_type="access")
            await project_service.get_owned_project(project_id, user_id)
        else:
            raise AuthenticationError("Private bucket requires authentication.")

    data, content_type = await service.download_object(project_id, bucket, object_path)
    return Response(content=data, media_type=content_type)


@router.delete("/buckets/{bucket}/objects/{object_path:path}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_object(
    project_id: UUID,
    bucket: str,
    object_path: str,
    _auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[StorageService, Depends(get_storage_service)],
) -> None:
    """Delete an object from a bucket."""
    await service.delete_object(project_id, bucket, object_path)


@router.post("/buckets/{bucket}/sign/{object_path:path}", response_model=SignUrlResponse)
async def sign_object_url(
    project_id: UUID,
    bucket: str,
    object_path: str,
    payload: SignUrlRequest,
    _auth_ctx: Annotated[ProjectAuthContext, Depends(get_project_context)],
    service: Annotated[StorageService, Depends(get_storage_service)],
) -> SignUrlResponse:
    """Generate a presigned download URL for an object."""
    return await service.create_signed_url(project_id, bucket, object_path, payload.expires_in)
