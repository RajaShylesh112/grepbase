from __future__ import annotations

import re
from typing import Any
from uuid import UUID

import asyncpg

from app.core.exceptions import BadRequestError, NotFoundError
from app.models.rest import ColumnMetadata, RestListResponse, TableMetadata
from app.services.project_service import ProjectService, validate_schema_name

_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}$")


def _validate_identifier(name: str, kind: str = "identifier") -> str:
    if not _IDENTIFIER_RE.match(name):
        raise BadRequestError(
            f"Invalid {kind} name '{name}'.",
            code="INVALID_IDENTIFIER",
        )
    return name


def _coerce_pk_value(raw_id: str, data_type: str) -> Any:
    if data_type == "uuid":
        try:
            return UUID(raw_id)
        except ValueError as exc:
            raise BadRequestError("Invalid UUID primary key.", code="INVALID_PRIMARY_KEY") from exc
    if data_type in {"integer", "bigint", "smallint"}:
        try:
            return int(raw_id)
        except ValueError as exc:
            raise BadRequestError("Invalid integer primary key.", code="INVALID_PRIMARY_KEY") from exc
    return raw_id


class RestService:
    """Service providing catalog-validated Auto-REST CRUD for tenant tables."""

    def __init__(self, pool: asyncpg.Pool, project_service: ProjectService) -> None:
        self._pool = pool
        self._project_service = project_service

    async def _get_table_columns(
        self,
        conn: asyncpg.Connection,
        schema_name: str,
        table_name: str,
    ) -> dict[str, str]:
        _validate_identifier(table_name, "table")
        rows = await conn.fetch(
            """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = $1 AND table_name = $2
            ORDER BY ordinal_position
            """,
            schema_name,
            table_name,
        )
        if not rows:
            raise NotFoundError(
                f"Table '{table_name}' not found.",
                code="TABLE_NOT_FOUND",
            )
        return {row["column_name"]: row["data_type"] for row in rows}

    async def _get_primary_key(
        self,
        conn: asyncpg.Connection,
        schema_name: str,
        table_name: str,
    ) -> str:
        pk_col = await conn.fetchval(
            """
            SELECT kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
             AND tc.table_schema = kcu.table_schema
            WHERE tc.table_schema = $1
              AND tc.table_name = $2
              AND tc.constraint_type = 'PRIMARY KEY'
            ORDER BY kcu.ordinal_position
            LIMIT 1
            """,
            schema_name,
            table_name,
        )
        if pk_col is None:
            raise BadRequestError(
                f"Table '{table_name}' has no primary key.",
                code="NO_PRIMARY_KEY",
            )
        return str(pk_col)

    async def list_tables(self, project_id: UUID, owner_id: UUID) -> list[TableMetadata]:
        """Discover all tables and columns inside a project's schema."""
        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT table_name, column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_schema = $1
                ORDER BY table_name, ordinal_position
                """,
                schema_name,
            )

        grouped: dict[str, list[ColumnMetadata]] = {}
        for row in rows:
            grouped.setdefault(row["table_name"], []).append(
                ColumnMetadata(
                    name=row["column_name"],
                    data_type=row["data_type"],
                    is_nullable=row["is_nullable"] == "YES",
                )
            )
        return [TableMetadata(name=name, columns=cols) for name, cols in grouped.items()]

    async def list_rows(
        self,
        project_id: UUID,
        owner_id: UUID,
        table_name: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> RestListResponse:
        """List rows from a tenant table with pagination."""
        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            await self._get_table_columns(conn, schema_name, table_name)
            total = await conn.fetchval(f'SELECT COUNT(*) FROM "{schema_name}"."{table_name}"')
            records = await conn.fetch(
                f'SELECT * FROM "{schema_name}"."{table_name}" LIMIT $1 OFFSET $2',
                limit,
                offset,
            )

        return RestListResponse(
            data=[dict(r) for r in records],
            total=int(total or 0),
            limit=limit,
            offset=offset,
        )

    async def insert_row(
        self,
        project_id: UUID,
        owner_id: UUID,
        table_name: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Insert a row into a tenant table using allowlisted column names."""
        if not payload:
            raise BadRequestError("Request body cannot be empty.", code="EMPTY_PAYLOAD")

        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            columns = await self._get_table_columns(conn, schema_name, table_name)
            for col in payload:
                _validate_identifier(col, "column")
                if col not in columns:
                    raise BadRequestError(
                        f"Column '{col}' does not exist on table '{table_name}'.",
                        code="INVALID_COLUMN",
                    )

            col_names = list(payload.keys())
            quoted_cols = ", ".join(f'"{c}"' for c in col_names)
            placeholders = ", ".join(f"${i}" for i in range(1, len(col_names) + 1))
            values = [payload[c] for c in col_names]

            try:
                record = await conn.fetchrow(
                    f'INSERT INTO "{schema_name}"."{table_name}" ({quoted_cols}) '
                    f"VALUES ({placeholders}) RETURNING *",
                    *values,
                )
            except asyncpg.PostgresError as exc:
                raise BadRequestError(str(exc), code="SQL_EXECUTION_ERROR") from exc

        return dict(record) if record is not None else {}

    async def update_row(
        self,
        project_id: UUID,
        owner_id: UUID,
        table_name: str,
        row_id: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Partially update a row by primary key."""
        if not payload:
            raise BadRequestError("Update body cannot be empty.", code="EMPTY_PAYLOAD")

        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            columns = await self._get_table_columns(conn, schema_name, table_name)
            pk_col = await self._get_primary_key(conn, schema_name, table_name)
            pk_val = _coerce_pk_value(row_id, columns[pk_col])

            for col in payload:
                _validate_identifier(col, "column")
                if col not in columns:
                    raise BadRequestError(
                        f"Column '{col}' does not exist on table '{table_name}'.",
                        code="INVALID_COLUMN",
                    )

            col_names = list(payload.keys())
            assignments = ", ".join(f'"{col}" = ${i}' for i, col in enumerate(col_names, start=1))
            pk_param_idx = len(col_names) + 1
            values = [payload[c] for c in col_names] + [pk_val]

            try:
                record = await conn.fetchrow(
                    f'UPDATE "{schema_name}"."{table_name}" SET {assignments} '
                    f'WHERE "{pk_col}" = ${pk_param_idx} RETURNING *',
                    *values,
                )
            except asyncpg.PostgresError as exc:
                raise BadRequestError(str(exc), code="SQL_EXECUTION_ERROR") from exc

        if record is None:
            raise NotFoundError(
                f"Row '{row_id}' not found in table '{table_name}'.",
                code="ROW_NOT_FOUND",
            )
        return dict(record)

    async def delete_row(
        self,
        project_id: UUID,
        owner_id: UUID,
        table_name: str,
        row_id: str,
    ) -> None:
        """Delete a row by primary key."""
        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            columns = await self._get_table_columns(conn, schema_name, table_name)
            pk_col = await self._get_primary_key(conn, schema_name, table_name)
            pk_val = _coerce_pk_value(row_id, columns[pk_col])

            deleted = await conn.fetchval(
                f'DELETE FROM "{schema_name}"."{table_name}" WHERE "{pk_col}" = $1 RETURNING "{pk_col}"',
                pk_val,
            )

        if deleted is None:
            raise NotFoundError(
                f"Row '{row_id}' not found in table '{table_name}'.",
                code="ROW_NOT_FOUND",
            )
