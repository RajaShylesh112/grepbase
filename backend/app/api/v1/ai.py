from __future__ import annotations

from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends

from app.api.v1.auth import get_current_user
from app.api.v1.projects import get_project_service
from app.core.config import Settings, get_settings
from app.core.db import get_db_pool
from app.models.ai import (
    AiOptimizeRequest,
    AiOptimizeResponse,
    AiRlsRequest,
    AiRlsResponse,
    AiSchemaRequest,
    AiSchemaResponse,
)
from app.models.auth import UserResponse
from app.services.ai.ai_service import AIService
from app.services.ai.provider import build_ai_provider
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects/{project_id}/ai", tags=["ai"])


def get_ai_service(
    pool: Annotated[asyncpg.Pool, Depends(get_db_pool)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AIService:
    """Provide an AIService instance backed by the configured AIProvider."""
    provider = build_ai_provider(settings)
    return AIService(pool, project_service, provider)


@router.post("/schema", response_model=AiSchemaResponse)
async def generate_schema(
    project_id: UUID,
    payload: AiSchemaRequest,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[AIService, Depends(get_ai_service)],
) -> AiSchemaResponse:
    """Generate and validate PostgreSQL DDL from a natural language description."""
    return await service.generate_schema(
        project_id,
        current_user.id,
        payload.prompt,
        apply=payload.apply,
    )


@router.post("/rls", response_model=AiRlsResponse)
async def generate_rls(
    project_id: UUID,
    payload: AiRlsRequest,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[AIService, Depends(get_ai_service)],
) -> AiRlsResponse:
    """Draft a PostgreSQL RLS policy from natural language."""
    return await service.generate_rls_policy(
        project_id,
        current_user.id,
        payload.table,
        payload.prompt,
    )


@router.post("/optimize", response_model=AiOptimizeResponse)
async def optimize_query(
    project_id: UUID,
    payload: AiOptimizeRequest,
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    service: Annotated[AIService, Depends(get_ai_service)],
) -> AiOptimizeResponse:
    """Run EXPLAIN (FORMAT JSON) and return AI query optimization recommendations."""
    return await service.optimize_query(project_id, current_user.id, payload.sql)
