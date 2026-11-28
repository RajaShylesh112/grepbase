"""create api_keys, storage_buckets, and grepbase_authenticated role

Revision ID: 0002_api_keys_storage
Revises: 0001_initial
Create Date: 2026-11-28
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_api_keys_storage"
down_revision: str | Sequence[str] | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'grepbase_authenticated') THEN
                CREATE ROLE grepbase_authenticated NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
            END IF;
        END
        $$;
        """
    )

    op.create_table(
        "api_keys",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("key_prefix", sa.String(length=24), nullable=False),
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("role IN ('anon', 'service_role')", name="chk_api_keys_role"),
        sa.ForeignKeyConstraint(["project_id"], ["public.projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key_hash", name="uq_api_keys_key_hash"),
        schema="public",
    )
    op.create_index("idx_api_keys_project_id", "api_keys", ["project_id"], schema="public")
    op.create_index("idx_api_keys_key_hash", "api_keys", ["key_hash"], unique=True, schema="public")

    op.create_table(
        "storage_buckets",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=63), nullable=False),
        sa.Column("s3_bucket_name", sa.String(length=128), nullable=False),
        sa.Column("is_public", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["project_id"], ["public.projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "name", name="uq_storage_buckets_project_name"),
        sa.UniqueConstraint("s3_bucket_name", name="uq_storage_buckets_s3_name"),
        schema="public",
    )
    op.create_index(
        "idx_storage_buckets_project_id",
        "storage_buckets",
        ["project_id"],
        schema="public",
    )


def downgrade() -> None:
    op.drop_index("idx_storage_buckets_project_id", table_name="storage_buckets", schema="public")
    op.drop_table("storage_buckets", schema="public")
    op.drop_index("idx_api_keys_key_hash", table_name="api_keys", schema="public")
    op.drop_index("idx_api_keys_project_id", table_name="api_keys", schema="public")
    op.drop_table("api_keys", schema="public")
