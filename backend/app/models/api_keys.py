from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

ApiKeyRole = Literal["anon", "service_role"]


class ApiKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    name: str
    role: ApiKeyRole
    key_prefix: str
    revoked_at: datetime | None = None
    created_at: datetime


class ApiKeyCreatedResponse(ApiKeyResponse):
    plaintext_key: str


class ProjectAuthContext(BaseModel):
    """Resolved execution context for tenant-scoped requests."""

    project_id: UUID
    schema_name: str
    role: Literal["anon", "service_role", "owner"]
    user_id: UUID | None = None
    bypass_rls: bool = False
