from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FunctionDeploy(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=63)
    code: str = Field(min_length=1)


class FunctionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    name: str
    code: str
    created_at: datetime
    updated_at: datetime


class SecretSetRequest(BaseModel):
    secrets: dict[str, str] = Field(min_length=1)


class SecretMetadataResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    updated_at: datetime


class FunctionInvokeResponse(BaseModel):
    result: Any
    duration_ms: int
