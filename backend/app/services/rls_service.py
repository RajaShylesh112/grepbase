from __future__ import annotations

import re
from uuid import UUID

import asyncpg

from app.core.exceptions import BadRequestError, NotFoundError
from app.models.rls import RlsPolicyCreate, RlsPolicyResponse, RlsToggleResponse
from app.services.project_service import ProjectService, validate_schema_name

_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}$")


def _validate_identifier(name: str, kind: str) -> str:
    if not _IDENTIFIER_RE.match(name):
        raise BadRequestError(f"Invalid {kind} name '{name}'.", code="INVALID_IDENTIFIER")
    return name


class RlsService:
    """Service managing PostgreSQL Row-Level Security policies on tenant tables."""

    def __init__(self, pool: asyncpg.Pool, project_service: ProjectService) -> None:
        self._pool = pool
        self._project_service = project_service

    async def _ensure_table_exists(
        self,
        conn: asyncpg.Connection,
        schema_name: str,
        table_name: str,
    ) -> None:
        _validate_identifier(table_name, "table")
        exists = await conn.fetchval(
            """
            SELECT 1
            FROM information_schema.tables
            WHERE table_schema = $1 AND table_name = $2
            """,
            schema_name,
            table_name,
        )
        if not exists:
            raise NotFoundError(f"Table '{table_name}' not found.", code="TABLE_NOT_FOUND")

    async def toggle_rls(
        self,
        project_id: UUID,
        owner_id: UUID,
        table_name: str,
        *,
        enabled: bool,
    ) -> RlsToggleResponse:
        """Enable or disable Row-Level Security on a tenant table."""
        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)
        action = "ENABLE" if enabled else "DISABLE"

        async with self._pool.acquire() as conn, conn.transaction():
            await self._ensure_table_exists(conn, schema_name, table_name)
            await conn.execute(
                f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "{schema_name}"."{table_name}" '
                "TO grepbase_authenticated"
            )
            await conn.execute(
                f'ALTER TABLE "{schema_name}"."{table_name}" {action} ROW LEVEL SECURITY'
            )

        return RlsToggleResponse(table=table_name, rls_enabled=enabled)

    async def list_policies(
        self,
        project_id: UUID,
        owner_id: UUID,
        table_name: str,
    ) -> list[RlsPolicyResponse]:
        """List PostgreSQL RLS policies configured on a tenant table."""
        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn:
            await self._ensure_table_exists(conn, schema_name, table_name)
            rows = await conn.fetch(
                """
                SELECT policyname, cmd, qual, with_check
                FROM pg_policies
                WHERE schemaname = $1 AND tablename = $2
                ORDER BY policyname
                """,
                schema_name,
                table_name,
            )
        return [RlsPolicyResponse.model_validate(dict(r)) for r in rows]

    async def create_policy(
        self,
        project_id: UUID,
        owner_id: UUID,
        table_name: str,
        payload: RlsPolicyCreate,
    ) -> RlsPolicyResponse:
        """Create a PostgreSQL RLS policy on a tenant table."""
        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)
        policy_name = _validate_identifier(payload.name, "policy")

        if payload.using_expr is None and payload.with_check_expr is None:
            raise BadRequestError(
                "At least one of using_expr or with_check_expr is required.",
                code="RLS_POLICY_ERROR",
            )

        clauses = [
            f'CREATE POLICY "{policy_name}" ON "{schema_name}"."{table_name}"',
            f"FOR {payload.command}",
            "TO grepbase_authenticated",
        ]
        if payload.using_expr is not None:
            clauses.append(f"USING ({payload.using_expr})")
        if payload.with_check_expr is not None:
            clauses.append(f"WITH CHECK ({payload.with_check_expr})")
        ddl = " ".join(clauses)

        async with self._pool.acquire() as conn, conn.transaction():
            await self._ensure_table_exists(conn, schema_name, table_name)
            await conn.execute(
                f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "{schema_name}"."{table_name}" '
                "TO grepbase_authenticated"
            )
            await conn.execute(
                f'ALTER TABLE "{schema_name}"."{table_name}" ENABLE ROW LEVEL SECURITY'
            )
            try:
                await conn.execute(ddl)
            except asyncpg.PostgresError as exc:
                raise BadRequestError(str(exc), code="RLS_POLICY_ERROR") from exc

            row = await conn.fetchrow(
                """
                SELECT policyname, cmd, qual, with_check
                FROM pg_policies
                WHERE schemaname = $1 AND tablename = $2 AND policyname = $3
                """,
                schema_name,
                table_name,
                policy_name,
            )

        if row is None:
            return RlsPolicyResponse(
                policyname=policy_name,
                cmd=payload.command,
                qual=payload.using_expr,
                with_check=payload.with_check_expr,
            )
        return RlsPolicyResponse.model_validate(dict(row))

    async def drop_policy(
        self,
        project_id: UUID,
        owner_id: UUID,
        table_name: str,
        policy_name: str,
    ) -> None:
        """Drop an RLS policy from a tenant table."""
        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)
        valid_policy = _validate_identifier(policy_name, "policy")

        async with self._pool.acquire() as conn, conn.transaction():
            await self._ensure_table_exists(conn, schema_name, table_name)
            await conn.execute(
                f'DROP POLICY IF EXISTS "{valid_policy}" ON "{schema_name}"."{table_name}"'
            )
