from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AiSchemaRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    apply: bool = False


class AiSchemaResponse(BaseModel):
    sql: str
    applied: bool = False


class AiRlsRequest(BaseModel):
    table: str = Field(min_length=1, max_length=63)
    prompt: str = Field(min_length=3, max_length=2000)


class AiRlsResponse(BaseModel):
    name: str
    command: str
    using_expr: str | None = None
    with_check_expr: str | None = None


class AiOptimizeRequest(BaseModel):
    sql: str = Field(min_length=6, max_length=5000)


class AiOptimizeResponse(BaseModel):
    explain_plan: list[dict[str, Any]]
    recommendations: str
