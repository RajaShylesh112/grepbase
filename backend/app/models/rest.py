from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ColumnMetadata(BaseModel):
    name: str
    data_type: str
    is_nullable: bool


class TableMetadata(BaseModel):
    name: str
    columns: list[ColumnMetadata]


class RestListResponse(BaseModel):
    data: list[dict[str, Any]]
    total: int
    limit: int
    offset: int
