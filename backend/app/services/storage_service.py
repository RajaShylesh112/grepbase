from __future__ import annotations

import asyncio
import re
from typing import Any
from uuid import UUID

import asyncpg
import boto3
from botocore.client import Config as BotoConfig
from botocore.exceptions import ClientError

from app.core.config import Settings
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models.storage import BucketCreate, BucketResponse, ObjectInfo, SignUrlResponse
from app.services.project_service import ProjectService

_BUCKET_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$")


def _validate_bucket_name(name: str) -> str:
    if not _BUCKET_NAME_RE.match(name):
        raise BadRequestError(
            "Bucket name must be 3-63 lowercase alphanumeric characters or hyphens.",
            code="INVALID_BUCKET_NAME",
        )
    return name


class StorageService:
    """Service managing S3-compatible buckets and objects via RustFS/MinIO."""

    def __init__(
        self,
        pool: asyncpg.Pool,
        project_service: ProjectService,
        settings: Settings,
        s3_client: Any | None = None,
    ) -> None:
        self._pool = pool
        self._project_service = project_service
        self._settings = settings
        self._s3 = s3_client or boto3.client(
            "s3",
            endpoint_url=settings.minio_endpoint,
            aws_access_key_id=settings.minio_root_user,
            aws_secret_access_key=settings.minio_root_password,
            region_name="us-east-1",
            config=BotoConfig(signature_version="s3v4", s3={"addressing_style": "path"}),
        )

    async def create_bucket(
        self,
        project_id: UUID,
        owner_id: UUID,
        payload: BucketCreate,
    ) -> BucketResponse:
        """Create a storage bucket in S3 and record its metadata."""
        await self._project_service.get_owned_project(project_id, owner_id)
        bucket_name = _validate_bucket_name(payload.name)
        s3_bucket = f"gb-{project_id.hex[:12]}-{bucket_name}"

        await asyncio.to_thread(self._create_s3_bucket, s3_bucket)

        async with self._pool.acquire() as conn:
            try:
                row = await conn.fetchrow(
                    """
                    INSERT INTO public.storage_buckets (project_id, name, s3_bucket_name, is_public)
                    VALUES ($1, $2, $3, $4)
                    RETURNING id, project_id, name, is_public, created_at
                    """,
                    project_id,
                    bucket_name,
                    s3_bucket,
                    payload.is_public,
                )
            except asyncpg.UniqueViolationError as exc:
                raise ConflictError(
                    f"Bucket '{bucket_name}' already exists.",
                    code="BUCKET_ALREADY_EXISTS",
                ) from exc

        return BucketResponse.model_validate(dict(row))

    def _create_s3_bucket(self, s3_bucket: str) -> None:
        try:
            self._s3.create_bucket(Bucket=s3_bucket)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code not in {"BucketAlreadyOwnedByYou", "BucketAlreadyExists"}:
                raise BadRequestError(f"Storage backend error: {exc}", code="STORAGE_ERROR") from exc

    async def list_buckets(self, project_id: UUID, owner_id: UUID) -> list[BucketResponse]:
        """List all storage buckets belonging to an owned project."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, project_id, name, is_public, created_at
                FROM public.storage_buckets
                WHERE project_id = $1
                ORDER BY created_at ASC
                """,
                project_id,
            )
        return [BucketResponse.model_validate(dict(r)) for r in rows]

    async def delete_bucket(
        self,
        project_id: UUID,
        owner_id: UUID,
        bucket_name: str,
    ) -> None:
        """Delete a storage bucket from S3 and metadata."""
        await self._project_service.get_owned_project(project_id, owner_id)
        bucket = await self.get_bucket_record(project_id, bucket_name)
        await asyncio.to_thread(self._s3.delete_bucket, Bucket=bucket["s3_bucket_name"])
        async with self._pool.acquire() as conn:
            await conn.execute(
                "DELETE FROM public.storage_buckets WHERE id = $1",
                bucket["id"],
            )

    async def get_bucket_record(self, project_id: UUID, bucket_name: str) -> dict[str, Any]:
        """Look up a project's bucket metadata record."""
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT id, project_id, name, s3_bucket_name, is_public, created_at
                FROM public.storage_buckets
                WHERE project_id = $1 AND name = $2
                """,
                project_id,
                bucket_name,
            )
        if row is None:
            raise NotFoundError(f"Bucket '{bucket_name}' not found.", code="BUCKET_NOT_FOUND")
        return dict(row)

    async def upload_object(
        self,
        project_id: UUID,
        bucket_name: str,
        object_path: str,
        data: bytes,
        content_type: str,
    ) -> ObjectInfo:
        """Upload bytes to an S3 object."""
        bucket = await self.get_bucket_record(project_id, bucket_name)
        clean_path = object_path.lstrip("/")
        if not clean_path:
            raise BadRequestError("Object path cannot be empty.", code="INVALID_OBJECT_PATH")

        await asyncio.to_thread(
            self._s3.put_object,
            Bucket=bucket["s3_bucket_name"],
            Key=clean_path,
            Body=data,
            ContentType=content_type,
        )
        return ObjectInfo(key=clean_path, size=len(data))

    async def list_objects(
        self,
        project_id: UUID,
        bucket_name: str,
        prefix: str = "",
    ) -> list[ObjectInfo]:
        """List objects inside a bucket."""
        bucket = await self.get_bucket_record(project_id, bucket_name)
        resp = await asyncio.to_thread(
            self._s3.list_objects_v2,
            Bucket=bucket["s3_bucket_name"],
            Prefix=prefix,
        )
        contents = resp.get("Contents", [])
        return [
            ObjectInfo(
                key=item["Key"],
                size=int(item["Size"]),
                last_modified=item.get("LastModified"),
            )
            for item in contents
        ]

    async def download_object(
        self,
        project_id: UUID,
        bucket_name: str,
        object_path: str,
    ) -> tuple[bytes, str]:
        """Download object bytes and content-type from S3."""
        bucket = await self.get_bucket_record(project_id, bucket_name)
        clean_path = object_path.lstrip("/")
        try:
            resp = await asyncio.to_thread(
                self._s3.get_object,
                Bucket=bucket["s3_bucket_name"],
                Key=clean_path,
            )
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code in {"NoSuchKey", "404"}:
                raise NotFoundError(f"Object '{clean_path}' not found.", code="OBJECT_NOT_FOUND") from exc
            raise BadRequestError(f"Storage error: {exc}", code="STORAGE_ERROR") from exc

        body = await asyncio.to_thread(resp["Body"].read)
        content_type = resp.get("ContentType", "application/octet-stream")
        return body, content_type

    async def delete_object(
        self,
        project_id: UUID,
        bucket_name: str,
        object_path: str,
    ) -> None:
        """Delete an object from S3."""
        bucket = await self.get_bucket_record(project_id, bucket_name)
        clean_path = object_path.lstrip("/")
        await asyncio.to_thread(
            self._s3.delete_object,
            Bucket=bucket["s3_bucket_name"],
            Key=clean_path,
        )

    async def create_signed_url(
        self,
        project_id: UUID,
        bucket_name: str,
        object_path: str,
        expires_in: int,
    ) -> SignUrlResponse:
        """Generate a presigned GET URL for an object."""
        bucket = await self.get_bucket_record(project_id, bucket_name)
        clean_path = object_path.lstrip("/")
        url = await asyncio.to_thread(
            self._s3.generate_presigned_url,
            "get_object",
            Params={"Bucket": bucket["s3_bucket_name"], "Key": clean_path},
            ExpiresIn=expires_in,
        )
        return SignUrlResponse(signed_url=str(url), expires_in=expires_in)
