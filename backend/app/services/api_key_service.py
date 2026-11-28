from __future__ import annotations

import hashlib
import json
import secrets
from typing import TYPE_CHECKING
from uuid import UUID

import asyncpg
import redis.asyncio as aioredis

from app.core.exceptions import AuthenticationError, NotFoundError
from app.models.api_keys import ApiKeyCreatedResponse, ApiKeyResponse, ApiKeyRole

if TYPE_CHECKING:
    from app.services.project_service import ProjectService

_CACHE_TTL_SECONDS = 60


def hash_api_key(raw_key: str) -> str:
    """Return the SHA-256 hex digest of a plaintext API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def generate_api_key(role: ApiKeyRole) -> tuple[str, str, str]:
    """Generate (plaintext_key, key_prefix, key_hash) for the given role."""
    prefix_tag = "gb_anon" if role == "anon" else "gb_service"
    raw_key = f"{prefix_tag}_{secrets.token_urlsafe(32)}"
    return raw_key, raw_key[:16], hash_api_key(raw_key)


class ApiKeyService:
    """Service managing project-scoped anon and service_role API keys."""

    def __init__(
        self,
        pool: asyncpg.Pool,
        project_service: ProjectService,
        redis_client: aioredis.Redis | None = None,
    ) -> None:
        self._pool = pool
        self._project_service = project_service
        self._redis = redis_client

    async def provision_default_keys(
        self,
        conn: asyncpg.Connection,
        project_id: UUID,
    ) -> list[ApiKeyCreatedResponse]:
        """Create default anon and service_role keys inside an existing DB transaction."""
        created: list[ApiKeyCreatedResponse] = []
        roles: tuple[tuple[ApiKeyRole, str], ...] = (
            ("anon", "Default anon key"),
            ("service_role", "Default service_role key"),
        )
        for role, name in roles:
            raw_key, key_prefix, key_hash = generate_api_key(role)
            row = await conn.fetchrow(
                """
                INSERT INTO public.api_keys (project_id, name, role, key_prefix, key_hash)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING id, project_id, name, role, key_prefix, revoked_at, created_at
                """,
                project_id,
                name,
                role,
                key_prefix,
                key_hash,
            )
            created.append(ApiKeyCreatedResponse(**dict(row), plaintext_key=raw_key))
        return created

    async def list_keys(self, project_id: UUID, owner_id: UUID) -> list[ApiKeyResponse]:
        """List all API keys (active and revoked) for an owned project."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, project_id, name, role, key_prefix, revoked_at, created_at
                FROM public.api_keys
                WHERE project_id = $1
                ORDER BY created_at ASC
                """,
                project_id,
            )
        return [ApiKeyResponse.model_validate(dict(r)) for r in rows]

    async def rotate_key(
        self,
        project_id: UUID,
        key_id: UUID,
        owner_id: UUID,
    ) -> ApiKeyCreatedResponse:
        """Invalidate the existing key hash and issue a new plaintext key."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn, conn.transaction():
            existing = await conn.fetchrow(
                """
                SELECT id, role, name, key_hash
                FROM public.api_keys
                WHERE id = $1 AND project_id = $2 AND revoked_at IS NULL
                """,
                key_id,
                project_id,
            )
            if existing is None:
                raise NotFoundError("Active API key not found.", code="API_KEY_NOT_FOUND")

            raw_key, key_prefix, new_hash = generate_api_key(existing["role"])
            updated = await conn.fetchrow(
                """
                UPDATE public.api_keys
                SET key_prefix = $1, key_hash = $2
                WHERE id = $3
                RETURNING id, project_id, name, role, key_prefix, revoked_at, created_at
                """,
                key_prefix,
                new_hash,
                key_id,
            )

        await self._invalidate_cache(existing["key_hash"])
        return ApiKeyCreatedResponse(**dict(updated), plaintext_key=raw_key)

    async def revoke_key(self, project_id: UUID, key_id: UUID, owner_id: UUID) -> None:
        """Revoke an active API key."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            old_hash = await conn.fetchval(
                """
                UPDATE public.api_keys
                SET revoked_at = now()
                WHERE id = $1 AND project_id = $2 AND revoked_at IS NULL
                RETURNING key_hash
                """,
                key_id,
                project_id,
            )
        if old_hash is None:
            raise NotFoundError("Active API key not found.", code="API_KEY_NOT_FOUND")
        await self._invalidate_cache(str(old_hash))

    async def resolve_api_key(
        self,
        raw_key: str,
        project_id: UUID,
    ) -> tuple[ApiKeyRole, str]:
        """Resolve an incoming apikey header for a project, returning (role, schema_name)."""
        key_hash = hash_api_key(raw_key)
        cache_key = f"apikey:{key_hash}"

        if self._redis is not None:
            cached = await self._redis.get(cache_key)
            if cached:
                data = json.loads(cached)
                if UUID(data["project_id"]) != project_id:
                    raise AuthenticationError("API key does not match project.", code="INVALID_API_KEY")
                return data["role"], data["schema_name"]

        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT k.project_id, k.role, p.schema_name
                FROM public.api_keys k
                JOIN public.projects p ON p.id = k.project_id
                WHERE k.key_hash = $1 AND k.revoked_at IS NULL
                """,
                key_hash,
            )

        if row is None:
            raise AuthenticationError("Invalid or revoked API key.", code="INVALID_API_KEY")
        if row["project_id"] != project_id:
            raise AuthenticationError("API key does not match project.", code="INVALID_API_KEY")

        if self._redis is not None:
            await self._redis.setex(
                cache_key,
                _CACHE_TTL_SECONDS,
                json.dumps(
                    {
                        "project_id": str(row["project_id"]),
                        "role": row["role"],
                        "schema_name": row["schema_name"],
                    }
                ),
            )
        return row["role"], str(row["schema_name"])

    async def _invalidate_cache(self, key_hash: str) -> None:
        if self._redis is not None:
            await self._redis.delete(f"apikey:{key_hash}")
