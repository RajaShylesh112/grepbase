from __future__ import annotations

import ast
import asyncio
import json
import re
import sys
import time
from typing import Any
from uuid import UUID

import asyncpg

from app.core.exceptions import BadRequestError, GrepBaseError, NotFoundError
from app.models.functions import (
    FunctionDeploy,
    FunctionInvokeResponse,
    FunctionResponse,
    SecretMetadataResponse,
)
from app.services.project_service import ProjectService

_FUNC_NAME_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_-]{0,62}$")
_SECRET_KEY_RE = re.compile(r"^[A-Z_][A-Z0-9_]{0,127}$")
_EXECUTION_TIMEOUT_SECONDS = 5.0

_RUNNER_SCRIPT = """
import json, sys
payload = json.loads(sys.stdin.read())
namespace = {}
exec(compile(payload["code"], "<function>", "exec"), namespace)
handler = namespace.get("handler")
if not callable(handler):
    raise RuntimeError("Function must define callable handler(event, env).")
result = handler(payload["event"], payload["env"])
print(json.dumps({"result": result}))
"""


class FunctionService:
    """Service managing deployed Python serverless functions and project secrets."""

    def __init__(self, pool: asyncpg.Pool, project_service: ProjectService) -> None:
        self._pool = pool
        self._project_service = project_service

    async def deploy_function(
        self,
        project_id: UUID,
        owner_id: UUID,
        payload: FunctionDeploy,
    ) -> FunctionResponse:
        """Validate Python syntax and deploy or update a project function."""
        if not _FUNC_NAME_RE.match(payload.name):
            raise BadRequestError(
                f"Invalid function name '{payload.name}'.",
                code="INVALID_FUNCTION_NAME",
            )
        try:
            ast.parse(payload.code)
        except SyntaxError as exc:
            raise BadRequestError(
                f"Python syntax error on line {exc.lineno}: {exc.msg}",
                code="INVALID_FUNCTION_CODE",
            ) from exc

        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO public.functions (project_id, name, code)
                VALUES ($1, $2, $3)
                ON CONFLICT (project_id, name)
                DO UPDATE SET code = EXCLUDED.code, updated_at = now()
                RETURNING id, project_id, name, code, created_at, updated_at
                """,
                project_id,
                payload.name,
                payload.code,
            )
        return FunctionResponse.model_validate(dict(row))

    async def list_functions(self, project_id: UUID, owner_id: UUID) -> list[FunctionResponse]:
        """List deployed functions for an owned project."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, project_id, name, code, created_at, updated_at
                FROM public.functions
                WHERE project_id = $1
                ORDER BY name ASC
                """,
                project_id,
            )
        return [FunctionResponse.model_validate(dict(r)) for r in rows]

    async def delete_function(self, project_id: UUID, owner_id: UUID, name: str) -> None:
        """Delete a deployed function."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            deleted = await conn.fetchval(
                "DELETE FROM public.functions WHERE project_id = $1 AND name = $2 RETURNING id",
                project_id,
                name,
            )
        if deleted is None:
            raise NotFoundError(f"Function '{name}' not found.", code="FUNCTION_NOT_FOUND")

    async def set_secrets(
        self,
        project_id: UUID,
        owner_id: UUID,
        secrets: dict[str, str],
    ) -> list[SecretMetadataResponse]:
        """Upsert project function secrets."""
        await self._project_service.get_owned_project(project_id, owner_id)
        for key in secrets:
            if not _SECRET_KEY_RE.match(key):
                raise BadRequestError(
                    f"Secret key '{key}' must be UPPER_SNAKE_CASE.",
                    code="INVALID_SECRET_KEY",
                )

        results: list[SecretMetadataResponse] = []
        async with self._pool.acquire() as conn, conn.transaction():
            for key, value in secrets.items():
                row = await conn.fetchrow(
                    """
                    INSERT INTO public.function_secrets (project_id, key, value)
                    VALUES ($1, $2, $3)
                    ON CONFLICT (project_id, key)
                    DO UPDATE SET value = EXCLUDED.value, updated_at = now()
                    RETURNING key, updated_at
                    """,
                    project_id,
                    key,
                    value,
                )
                results.append(SecretMetadataResponse.model_validate(dict(row)))
        return results

    async def list_secrets(
        self,
        project_id: UUID,
        owner_id: UUID,
    ) -> list[SecretMetadataResponse]:
        """List secret key names (without values) for an owned project."""
        await self._project_service.get_owned_project(project_id, owner_id)
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT key, updated_at
                FROM public.function_secrets
                WHERE project_id = $1
                ORDER BY key ASC
                """,
                project_id,
            )
        return [SecretMetadataResponse.model_validate(dict(r)) for r in rows]

    async def invoke_function(
        self,
        project_id: UUID,
        name: str,
        event: dict[str, Any],
        *,
        timeout_seconds: float = _EXECUTION_TIMEOUT_SECONDS,
    ) -> FunctionInvokeResponse:
        """Execute a deployed Python function in an isolated subprocess with project secrets."""
        async with self._pool.acquire() as conn:
            code = await conn.fetchval(
                "SELECT code FROM public.functions WHERE project_id = $1 AND name = $2",
                project_id,
                name,
            )
            if code is None:
                raise NotFoundError(f"Function '{name}' not found.", code="FUNCTION_NOT_FOUND")
            secret_rows = await conn.fetch(
                "SELECT key, value FROM public.function_secrets WHERE project_id = $1",
                project_id,
            )

        env_secrets = {r["key"]: r["value"] for r in secret_rows}
        stdin_bytes = json.dumps({"code": code, "event": event, "env": env_secrets}).encode("utf-8")

        start = time.monotonic()
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-c",
            _RUNNER_SCRIPT,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env={"PYTHONIOENCODING": "utf-8"},
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(stdin_bytes),
                timeout=timeout_seconds,
            )
        except TimeoutError as exc:
            proc.kill()
            await proc.communicate()
            raise GrepBaseError(
                f"Function '{name}' exceeded {timeout_seconds}s timeout.",
                code="FUNCTION_TIMEOUT",
                status_code=504,
            ) from exc

        duration_ms = int((time.monotonic() - start) * 1000)
        if proc.returncode != 0:
            err_msg = stderr.decode("utf-8", errors="replace").strip()
            raise BadRequestError(
                f"Function execution failed: {err_msg}",
                code="FUNCTION_EXECUTION_ERROR",
            )

        output = json.loads(stdout.decode("utf-8"))
        return FunctionInvokeResponse(result=output.get("result"), duration_ms=duration_ms)
