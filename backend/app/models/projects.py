from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.api_keys import ApiKeyCreatedResponse


class ProjectCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    name: str
    schema_name: str
    created_at: datetime
    api_keys: list[ApiKeyCreatedResponse] = []


class SqlExecuteRequest(BaseModel):
    sql: str = Field(min_length=1)


class SqlExecuteResponse(BaseModel):
    rows: list[dict[str, Any]] = []
    row_count: int = 0
    command: str | None = None
