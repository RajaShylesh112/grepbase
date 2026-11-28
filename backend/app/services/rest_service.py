from __future__ import annotations

import re
from typing import Any
from uuid import UUID

import asyncpg

from app.core.exceptions import BadRequestError, NotFoundError
from app.models.api_keys import ProjectAuthContext
from app.models.rest import ColumnMetadata, RestListResponse, TableMetadata
from app.services.project_service import ProjectService, validate_schema_name

_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}$")
_FILTER_OPS: dict[str, str] = {
    "eq": "=",
    "neq": "!=",
    "gt": ">",
    "lt": "<",
    "gte": ">=",
    "lte": "<=",
    "ilike": "ILIKE",
}


def _validate_identifier(name: str, kind: str = "identifier") -> str:
    if not _IDENTIFIER_RE.match(name):
        raise BadRequestError(
            f"Invalid {kind} name '{name}'.",
            code="INVALID_IDENTIFIER",
        )
    return name


def _coerce_value(raw: str, data_type: str, *, code: str = "INVALID_PRIMARY_KEY") -> Any:
    if data_type == "uuid":
        try:
            return UUID(raw)
        except ValueError as exc:
            raise BadRequestError(f"Invalid UUID value '{raw}'.", code=code) from exc
    if data_type in {"integer", "bigint", "smallint"}:
        try:
            return int(raw)
        except ValueError as exc:
            raise BadRequestError(f"Invalid integer value '{raw}'.", code=code) from exc
    if data_type in {"numeric", "double precision", "real"}:
        try:
            return float(raw)
        except ValueError as exc:
            raise BadRequestError(f"Invalid numeric value '{raw}'.", code=code) from exc
    if data_type == "boolean":
        lowered = raw.lower()
        if lowered == "true":
            return True
        if lowered == "false":
            return False
        raise BadRequestError(f"Invalid boolean value '{raw}'.", code=code)
    return raw


class RestService:
    """Service providing catalog-validated Auto-REST CRUD, querying, RLS, and RPC."""

    def __init__(self, pool: asyncpg.Pool, project_service: ProjectService) -> None:
        self._pool = pool
        self._project_service = project_service

    async def _apply_rls_context(
        self,
        conn: asyncpg.Connection,
        auth_ctx: ProjectAuthContext,
    ) -> None:
        if not auth_ctx.bypass_rls:
            await conn.execute("SET LOCAL ROLE grepbase_authenticated")
        await conn.execute("SELECT set_config('app.current_role', $1, true)", auth_ctx.role)
        await conn.execute(
            "SELECT set_config('app.current_user_id', $1, true)",
            str(auth_ctx.user_id) if auth_ctx.user_id else "",
        )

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
        auth_ctx: ProjectAuthContext,
        table_name: str,
        *,
        limit: int = 50,
        offset: int = 0,
        select: str | None = None,
        order: str | None = None,
        filters: dict[str, str] | None = None,
    ) -> RestListResponse:
        """List rows from a tenant table with filtering, sorting, projection, and RLS."""
        schema_name = validate_schema_name(auth_ctx.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            columns = await self._get_table_columns(conn, schema_name, table_name)

            select_sql = "*"
            if select:
                requested_cols = [c.strip() for c in select.split(",") if c.strip()]
                if not requested_cols:
                    raise BadRequestError("Empty select parameter.", code="INVALID_FILTER")
                for col in requested_cols:
                    if col not in columns:
                        raise BadRequestError(
                            f"Column '{col}' does not exist on '{table_name}'.",
                            code="INVALID_FILTER",
                        )
                select_sql = ", ".join(f'"{col}"' for col in requested_cols)

            where_clauses: list[str] = []
            params: list[Any] = []
            for col, expr in (filters or {}).items():
                if col not in columns:
                    raise BadRequestError(
                        f"Unknown filter column '{col}'.",
                        code="INVALID_FILTER",
                    )
                if "." not in expr:
                    raise BadRequestError(
                        f"Filter '{expr}' must use '<op>.<value>' format.",
                        code="INVALID_FILTER",
                    )
                op, raw_val = expr.split(".", 1)
                sql_op = _FILTER_OPS.get(op)
                if sql_op is None:
                    raise BadRequestError(
                        f"Unsupported filter operator '{op}'.",
                        code="INVALID_FILTER",
                    )
                params.append(
                    raw_val
                    if op == "ilike"
                    else _coerce_value(raw_val, columns[col], code="INVALID_FILTER")
                )
                idx = len(params)
                if op == "ilike":
                    where_clauses.append(f'"{col}"::text ILIKE ${idx}')
                else:
                    where_clauses.append(f'"{col}" {sql_op} ${idx}')

            where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

            order_sql = ""
            if order:
                if "." in order:
                    order_col, direction = order.split(".", 1)
                else:
                    order_col, direction = order, "asc"
                if order_col not in columns or direction.lower() not in {"asc", "desc"}:
                    raise BadRequestError(
                        f"Invalid order clause '{order}'.",
                        code="INVALID_FILTER",
                    )
                order_sql = f'ORDER BY "{order_col}" {direction.upper()}'

            await self._apply_rls_context(conn, auth_ctx)

            total = await conn.fetchval(
                f'SELECT COUNT(*) FROM "{schema_name}"."{table_name}" {where_sql}',
                *params,
            )
            limit_idx = len(params) + 1
            offset_idx = len(params) + 2
            records = await conn.fetch(
                f'SELECT {select_sql} FROM "{schema_name}"."{table_name}" '
                f"{where_sql} {order_sql} LIMIT ${limit_idx} OFFSET ${offset_idx}",
                *params,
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
        auth_ctx: ProjectAuthContext,
        table_name: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Insert a row into a tenant table under the caller's RLS context."""
        if not payload:
            raise BadRequestError("Request body cannot be empty.", code="EMPTY_PAYLOAD")

        schema_name = validate_schema_name(auth_ctx.schema_name)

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

            await self._apply_rls_context(conn, auth_ctx)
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
        auth_ctx: ProjectAuthContext,
        table_name: str,
        row_id: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Partially update a row by primary key under the caller's RLS context."""
        if not payload:
            raise BadRequestError("Update body cannot be empty.", code="EMPTY_PAYLOAD")

        schema_name = validate_schema_name(auth_ctx.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            columns = await self._get_table_columns(conn, schema_name, table_name)
            pk_col = await self._get_primary_key(conn, schema_name, table_name)
            pk_val = _coerce_value(row_id, columns[pk_col])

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

            await self._apply_rls_context(conn, auth_ctx)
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
        auth_ctx: ProjectAuthContext,
        table_name: str,
        row_id: str,
    ) -> None:
        """Delete a row by primary key under the caller's RLS context."""
        schema_name = validate_schema_name(auth_ctx.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            columns = await self._get_table_columns(conn, schema_name, table_name)
            pk_col = await self._get_primary_key(conn, schema_name, table_name)
            pk_val = _coerce_value(row_id, columns[pk_col])

            await self._apply_rls_context(conn, auth_ctx)
            deleted = await conn.fetchval(
                f'DELETE FROM "{schema_name}"."{table_name}" WHERE "{pk_col}" = $1 RETURNING "{pk_col}"',
                pk_val,
            )

        if deleted is None:
            raise NotFoundError(
                f"Row '{row_id}' not found in table '{table_name}'.",
                code="ROW_NOT_FOUND",
            )

    async def call_rpc(
        self,
        auth_ctx: ProjectAuthContext,
        fn_name: str,
        args: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Invoke a PostgreSQL function in the project's schema."""
        schema_name = validate_schema_name(auth_ctx.schema_name)
        _validate_identifier(fn_name, "function")

        for key in args:
            _validate_identifier(key, "argument")

        async with self._pool.acquire() as conn, conn.transaction():
            exists = await conn.fetchval(
                """
                SELECT 1
                FROM information_schema.routines
                WHERE routine_schema = $1 AND routine_name = $2
                """,
                schema_name,
                fn_name,
            )
            if not exists:
                raise NotFoundError(
                    f"Function '{fn_name}' not found.",
                    code="FUNCTION_NOT_FOUND",
                )

            arg_names = list(args.keys())
            named_args = ", ".join(f'"{name}" => ${i}' for i, name in enumerate(arg_names, start=1))
            values = [args[name] for name in arg_names]

            await self._apply_rls_context(conn, auth_ctx)
            try:
                records = await conn.fetch(
                    f'SELECT * FROM "{schema_name}"."{fn_name}"({named_args})',
                    *values,
                )
            except asyncpg.PostgresError as exc:
                raise BadRequestError(str(exc), code="RPC_EXECUTION_ERROR") from exc

        return [dict(r) for r in records]
