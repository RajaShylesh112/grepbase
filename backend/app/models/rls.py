from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RlsToggleRequest(BaseModel):
    enabled: bool


class RlsToggleResponse(BaseModel):
    table: str
    rls_enabled: bool


class RlsPolicyCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=63)
    command: Literal["SELECT", "INSERT", "UPDATE", "DELETE", "ALL"] = "ALL"
    using_expr: str | None = None
    with_check_expr: str | None = None


class RlsPolicyResponse(BaseModel):
    policyname: str
    cmd: str
    qual: str | None = None
    with_check: str | None = None
