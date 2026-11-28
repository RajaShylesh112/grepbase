from __future__ import annotations

import re
from uuid import UUID, uuid4

import asyncpg

from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.models.api_keys import ApiKeyCreatedResponse, ApiKeyRole
from app.models.projects import ProjectCreate, ProjectResponse, SqlExecuteResponse
from app.services.api_key_service import generate_api_key

_SCHEMA_NAME_RE = re.compile(r"^project_[0-9a-f]{32}$")


def validate_schema_name(schema_name: str) -> str:
    """Ensure schema_name strictly matches the provisioned project_<hex> format."""
    if not _SCHEMA_NAME_RE.match(schema_name):
        raise BadRequestError("Invalid project schema name.", code="INVALID_SCHEMA")
    return schema_name


class ProjectService:
    """Service managing multi-tenant projects and isolated PostgreSQL schemas."""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def create_project(self, owner_id: UUID, payload: ProjectCreate) -> ProjectResponse:
        """Create a project record and provision its isolated PostgreSQL schema."""
        project_id = uuid4()
        schema_name = f"project_{project_id.hex}"

        async with self._pool.acquire() as conn, conn.transaction():
            row = await conn.fetchrow(
                """
                INSERT INTO public.projects (id, owner_id, name, schema_name)
                VALUES ($1, $2, $3, $4)
                RETURNING id, owner_id, name, schema_name, created_at
                """,
                project_id,
                owner_id,
                payload.name,
                schema_name,
            )
            await conn.execute(f'CREATE SCHEMA "{schema_name}"')
            await conn.execute(f'GRANT USAGE ON SCHEMA "{schema_name}" TO grepbase_authenticated')
            await conn.execute(
                f'ALTER DEFAULT PRIVILEGES IN SCHEMA "{schema_name}" '
                "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO grepbase_authenticated"
            )
            await conn.execute(
                f'ALTER DEFAULT PRIVILEGES IN SCHEMA "{schema_name}" '
                "GRANT USAGE, SELECT ON SEQUENCES TO grepbase_authenticated"
            )

            created_keys: list[ApiKeyCreatedResponse] = []
            roles: tuple[tuple[ApiKeyRole, str], ...] = (
                ("anon", "Default anon key"),
                ("service_role", "Default service_role key"),
            )
            for role, name in roles:
                raw_key, key_prefix, key_hash = generate_api_key(role)
                key_row = await conn.fetchrow(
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
                created_keys.append(ApiKeyCreatedResponse(**dict(key_row), plaintext_key=raw_key))

        return ProjectResponse(**dict(row), api_keys=created_keys)

    async def list_projects(self, owner_id: UUID) -> list[ProjectResponse]:
        """List all projects owned by the given user."""
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, owner_id, name, schema_name, created_at
                FROM public.projects
                WHERE owner_id = $1
                ORDER BY created_at DESC
                """,
                owner_id,
            )
        return [ProjectResponse.model_validate(dict(row)) for row in rows]

    async def get_owned_project(self, project_id: UUID, owner_id: UUID) -> ProjectResponse:
        """Fetch a project and enforce that the requesting user is the owner."""
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT id, owner_id, name, schema_name, created_at
                FROM public.projects
                WHERE id = $1
                """,
                project_id,
            )
        if row is None:
            raise NotFoundError(f"Project '{project_id}' not found.")
        if row["owner_id"] != owner_id:
            raise ForbiddenError("You do not have permission to access this project.")
        return ProjectResponse.model_validate(dict(row))

    async def delete_project(self, project_id: UUID, owner_id: UUID) -> None:
        """Delete a project and cascade-drop its isolated PostgreSQL schema."""
        project = await self.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
            await conn.execute("DELETE FROM public.projects WHERE id = $1", project_id)

    async def execute_sql(
        self,
        project_id: UUID,
        owner_id: UUID,
        sql: str,
    ) -> SqlExecuteResponse:
        """Execute SQL scoped to the project's isolated schema."""
        project = await self.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute(f'SET LOCAL search_path TO "{schema_name}"')
            try:
                stmt = await conn.prepare(sql)
                if stmt.get_attributes():
                    records = await stmt.fetch()
                    rows = [dict(r) for r in records]
                    return SqlExecuteResponse(rows=rows, row_count=len(rows), command="SELECT")
                status_tag = await conn.execute(sql)
                return SqlExecuteResponse(rows=[], row_count=0, command=status_tag)
            except asyncpg.PostgresSyntaxError as exc:
                # Multi-statement scripts cannot be prepared; run via conn.execute if valid.
                if "cannot insert multiple commands into a prepared statement" in str(exc):
                    try:
                        status_tag = await conn.execute(sql)
                        return SqlExecuteResponse(rows=[], row_count=0, command=status_tag)
                    except asyncpg.PostgresError as inner_exc:
                        raise BadRequestError(
                            str(inner_exc),
                            code="SQL_EXECUTION_ERROR",
                        ) from inner_exc
                raise BadRequestError(str(exc), code="SQL_EXECUTION_ERROR") from exc
            except asyncpg.PostgresError as exc:
                raise BadRequestError(str(exc), code="SQL_EXECUTION_ERROR") from exc
