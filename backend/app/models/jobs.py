from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class JobCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    job_type: str = Field(min_length=1, max_length=120)
    payload: dict[str, Any] = {}
    max_attempts: int = Field(default=3, ge=1, le=10)


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    job_type: str
    payload: dict[str, Any] = {}
    status: str
    attempts: int
    max_attempts: int
    last_error: str | None = None
    result: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class CronCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    schedule: str = Field(min_length=9, max_length=64)
    job_type: str = Field(min_length=1, max_length=120)
    payload: dict[str, Any] = {}
    enabled: bool = True

    @field_validator("schedule")
    @classmethod
    def validate_cron_fields(cls, value: str) -> str:
        parts = value.split()
        if len(parts) != 5:
            raise ValueError("Cron schedule must have exactly 5 space-separated fields.")
        return value


class CronResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    name: str
    schedule: str
    job_type: str
    payload: dict[str, Any] = {}
    enabled: bool
    created_at: datetime
