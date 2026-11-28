from __future__ import annotations

import io
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.api.v1.storage import get_storage_service
from app.core.config import get_settings
from app.core.security import create_access_token
from app.main import create_app
from app.services.project_service import ProjectService
from app.services.storage_service import StorageService


def _auth_headers(user_id: UUID) -> dict[str, str]:
    token = create_access_token(user_id, get_settings())
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_create_bucket_and_upload_download_public(
    mock_db_pool: MagicMock,
    mock_db_conn: MagicMock,
    mock_redis: AsyncMock,
) -> None:
    user_id = uuid4()
    project_id = uuid4()
    bucket_id = uuid4()
    now = datetime.now(UTC)

    mock_s3 = MagicMock()
    mock_s3.create_bucket = MagicMock(return_value={})
    mock_s3.put_object = MagicMock(return_value={})
    mock_s3.get_object = MagicMock(
        return_value={"Body": io.BytesIO(b"hello-bytes"), "ContentType": "text/plain"}
    )
    mock_s3.generate_presigned_url = MagicMock(return_value="http://localhost:9000/signed-url")

    app = create_app()
    app.state.db_pool = mock_db_pool
    app.state.redis = mock_redis
    app.dependency_overrides[get_storage_service] = lambda: StorageService(
        mock_db_pool,
        ProjectService(mock_db_pool),
        get_settings(),
        s3_client=mock_s3,
    )

    from httpx import ASGITransport

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        mock_db_conn.fetchrow = AsyncMock(
            side_effect=[
                {"id": user_id, "email": "owner@grepbase.io", "created_at": now},
                {
                    "id": project_id,
                    "owner_id": user_id,
                    "name": "my-app",
                    "schema_name": f"project_{project_id.hex}",
                    "created_at": now,
                },
                {
                    "id": bucket_id,
                    "project_id": project_id,
                    "name": "avatars",
                    "is_public": True,
                    "created_at": now,
                },
            ]
        )

        create_resp = await client.post(
            f"/api/v1/projects/{project_id}/storage/buckets",
            json={"name": "avatars", "is_public": True},
            headers=_auth_headers(user_id),
        )
        assert create_resp.status_code == 201
        assert create_resp.json()["is_public"] is True

        bucket_rec = {
            "id": bucket_id,
            "project_id": project_id,
            "name": "avatars",
            "s3_bucket_name": f"gb-{project_id.hex[:12]}-avatars",
            "is_public": True,
            "created_at": now,
        }
        # Public download without auth headers
        mock_db_conn.fetchrow = AsyncMock(return_value=bucket_rec)
        dl_resp = await client.get(
            f"/api/v1/projects/{project_id}/storage/buckets/avatars/objects/hello.txt"
        )
        assert dl_resp.status_code == 200
        assert dl_resp.content == b"hello-bytes"

        # Private bucket blocks unauthenticated download
        private_bucket = {**bucket_rec, "is_public": False}
        mock_db_conn.fetchrow = AsyncMock(return_value=private_bucket)
        blocked_resp = await client.get(
            f"/api/v1/projects/{project_id}/storage/buckets/avatars/objects/secret.txt"
        )
        assert blocked_resp.status_code == 401

        # Presigned URL works for authorized owner
        mock_db_conn.fetchrow = AsyncMock(
            side_effect=[
                {
                    "id": project_id,
                    "owner_id": user_id,
                    "name": "my-app",
                    "schema_name": f"project_{project_id.hex}",
                    "created_at": now,
                },
                private_bucket,
            ]
        )
        sign_resp = await client.post(
            f"/api/v1/projects/{project_id}/storage/buckets/avatars/sign/secret.txt",
            json={"expires_in": 60},
            headers=_auth_headers(user_id),
        )
        assert sign_resp.status_code == 200
        assert sign_resp.json()["signed_url"] == "http://localhost:9000/signed-url"
