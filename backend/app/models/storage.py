from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class BucketCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=3, max_length=63)
    is_public: bool = False


class BucketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    name: str
    is_public: bool
    created_at: datetime


class ObjectInfo(BaseModel):
    key: str
    size: int
    last_modified: datetime | None = None


class SignUrlRequest(BaseModel):
    expires_in: int = Field(default=60, ge=1, le=604800)


class SignUrlResponse(BaseModel):
    signed_url: str
    expires_in: int
