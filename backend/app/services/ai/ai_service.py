from __future__ import annotations

import json
import re
from typing import Any
from uuid import UUID

import asyncpg

from app.core.exceptions import BadRequestError
from app.models.ai import AiOptimizeResponse, AiRlsResponse, AiSchemaResponse
from app.services.ai.provider import AIProvider
from app.services.project_service import ProjectService, validate_schema_name

_FORBIDDEN_DDL_RE = re.compile(
    r"\b(DROP\s+DATABASE|DROP\s+SCHEMA|DROP\s+ROLE|ALTER\s+SYSTEM|COPY\s+|GRANT\s+|REVOKE\s+)\b",
    re.IGNORECASE,
)
_ALLOWED_DDL_RE = re.compile(r"\b(CREATE\s+TABLE|CREATE\s+INDEX|ALTER\s+TABLE)\b", re.IGNORECASE)


def strip_code_fences(raw: str) -> str:
    """Remove optional markdown ```sql / ```json code fences from LLM output."""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2:
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def validate_schema_ddl(sql: str) -> str:
    """Validate that AI-generated DDL is safe and contains table/index creation."""
    cleaned = strip_code_fences(sql)
    if not cleaned:
        raise BadRequestError("Generated SQL is empty.", code="UNSAFE_GENERATED_SQL")
    if _FORBIDDEN_DDL_RE.search(cleaned):
        raise BadRequestError(
            "Generated SQL contains forbidden administrative or destructive statements.",
            code="UNSAFE_GENERATED_SQL",
        )
    if not _ALLOWED_DDL_RE.search(cleaned):
        raise BadRequestError(
            "Generated SQL must contain CREATE TABLE, CREATE INDEX, or ALTER TABLE.",
            code="UNSAFE_GENERATED_SQL",
        )
    return cleaned


class AIService:
    """Service orchestrating AI schema generation, RLS drafting, and query optimization."""

    def __init__(
        self,
        pool: asyncpg.Pool,
        project_service: ProjectService,
        provider: AIProvider,
    ) -> None:
        self._pool = pool
        self._project_service = project_service
        self._provider = provider

    async def generate_schema(
        self,
        project_id: UUID,
        owner_id: UUID,
        prompt: str,
        *,
        apply: bool = False,
    ) -> AiSchemaResponse:
        """Convert natural language to validated PostgreSQL DDL, optionally applying it."""
        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        llm_prompt = (
            "Generate valid PostgreSQL CREATE TABLE DDL (no schema prefix, no markdown) "
            f"for the following requirement:\n{prompt}"
        )
        raw_sql = await self._provider.generate(llm_prompt)
        validated_sql = validate_schema_ddl(raw_sql)

        if apply:
            async with self._pool.acquire() as conn, conn.transaction():
                await conn.execute(f'SET LOCAL search_path TO "{schema_name}"')
                try:
                    await conn.execute(validated_sql)
                except asyncpg.PostgresError as exc:
                    raise BadRequestError(str(exc), code="SQL_EXECUTION_ERROR") from exc

        return AiSchemaResponse(sql=validated_sql, applied=apply)

    async def generate_rls_policy(
        self,
        project_id: UUID,
        owner_id: UUID,
        table: str,
        prompt: str,
    ) -> AiRlsResponse:
        """Draft a PostgreSQL RLS policy definition from natural language."""
        await self._project_service.get_owned_project(project_id, owner_id)
        llm_prompt = (
            f"Generate a PostgreSQL RLS policy JSON for table '{table}' using "
            "current_setting('app.current_user_id', true) where appropriate. "
            'Return ONLY JSON with keys: "name", "command" (SELECT|INSERT|UPDATE|DELETE|ALL), '
            '"using_expr", "with_check_expr". Requirement:\n'
            f"{prompt}"
        )
        raw = await self._provider.generate(llm_prompt)
        try:
            data = json.loads(strip_code_fences(raw))
        except json.JSONDecodeError as exc:
            raise BadRequestError(
                "AI returned invalid JSON for RLS policy.",
                code="AI_INVALID_OUTPUT",
            ) from exc
        return AiRlsResponse.model_validate(data)

    async def optimize_query(
        self,
        project_id: UUID,
        owner_id: UUID,
        sql: str,
    ) -> AiOptimizeResponse:
        """Run EXPLAIN (FORMAT JSON) on a SELECT query and return AI recommendations."""
        stripped = sql.strip().rstrip(";")
        if not re.match(r"^(SELECT|WITH)\b", stripped, re.IGNORECASE):
            raise BadRequestError(
                "Only SELECT or WITH queries can be analyzed with EXPLAIN.",
                code="INVALID_QUERY",
            )

        project = await self._project_service.get_owned_project(project_id, owner_id)
        schema_name = validate_schema_name(project.schema_name)

        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute(f'SET LOCAL search_path TO "{schema_name}"')
            try:
                plan_raw = await conn.fetchval(f"EXPLAIN (FORMAT JSON) {stripped}")
            except asyncpg.PostgresError as exc:
                raise BadRequestError(str(exc), code="SQL_EXECUTION_ERROR") from exc

        plan: list[dict[str, Any]] = (
            json.loads(plan_raw) if isinstance(plan_raw, str) else list(plan_raw or [])
        )
        recommendations = await self._provider.generate(
            f"Analyze this PostgreSQL query and EXPLAIN plan and suggest concise index/query "
            f"optimizations:\nQuery: {stripped}\nPlan: {json.dumps(plan)}"
        )
        return AiOptimizeResponse(explain_plan=plan, recommendations=recommendations.strip())
