# Proposal

## Why

GrepBase currently has only documentation (`README.md`, `CODING_STANDARDS.md`) and no runnable backend or infrastructure. To hit full Supabase-parity features within a 1-month (60-hour) Path B schedule, we need the foundational runtime, authentication, multi-tenant database provisioning, and automatic REST API layer in place first so every subsequent pillar (RLS, Storage, Realtime, Jobs, AI, and Dashboard) has a working platform to build on.

## What Changes

- Stand up the local self-hosted Docker Compose stack (`postgres`, `redis`, `minio`, `api`) with health checks, `.env.example`, and Alembic migrations for platform tables.
- Implement core FastAPI application skeleton following `CODING_STANDARDS.md` (Pydantic v2 settings, `asyncpg` pool, global exception handling, `/health`).
- Implement platform user authentication (`signup`, `login`, `refresh`, `me`) using Argon2 password hashing and short-lived JWT access/refresh tokens.
- Implement multi-tenant project provisioning using schema-per-tenant isolation (`project_<id>`) in PostgreSQL, plus a validated SQL execution endpoint for the SQL Editor.
- Implement dynamic Auto-REST CRUD endpoints (`/api/v1/rest/{table}`) backed by `information_schema` introspection and parameterized `asyncpg` queries.

## Capabilities

### New Capabilities
- `platform-infra`: Self-hosted Docker Compose runtime (PostgreSQL, Redis, MinIO, FastAPI), environment configuration, health checks, and Alembic schema migrations.
- `user-auth`: Platform user registration, Argon2 password hashing, JWT access/refresh token issuance and verification, and authenticated user context.
- `project-provisioning`: Multi-tenant project lifecycle management with PostgreSQL schema-per-tenant (`project_<id>`) isolation and SQL query execution.
- `auto-rest-api`: Dynamic REST CRUD operations (`GET`, `POST`, `PATCH`, `DELETE`) generated from tenant PostgreSQL table metadata via `information_schema`.

### Modified Capabilities

## Impact

- Creates `backend/` (FastAPI app, core config/security/db, models, services, API v1 routes, tests).
- Creates `migrations/` (Alembic configuration and initial platform schema migration).
- Creates `docker-compose.yml`, `docker-compose.dev.yml`, and `.env.example` at the repository root.
- Establishes the `public` schema for GrepBase platform tables (`users`, `projects`) and `project_<id>` schemas for tenant data.
