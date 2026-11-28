# Design

## Context

See [proposal.md](./proposal.md) for motivation and scope. We are starting from an empty codebase with only documentation (`README.md`, `CODING_STANDARDS.md`) and OpenSpec initialized. All backend code must follow `CODING_STANDARDS.md`: Python 3.12+, FastAPI, `asyncpg` (async all the way down), Pydantic v2, thin routes delegating to services, and structured JSON errors (`{"error": {"code", "message", "details"}}`).

## Goals / Non-Goals

**Goals:**
- Stand up a single-command self-hosted Docker Compose stack (`postgres`, `redis`, `minio`, `api`) that mirrors Supabase's core infrastructure using Path B (composed engines + unified FastAPI backend).
- Establish clean separation between platform data (`public` schema: `users`, `projects`) and tenant data (`project_<id>` schemas).
- Provide a safe, SQL-injection-proof Auto-REST layer over `asyncpg` without requiring a separate PostgREST binary.
- Ensure every module is testable with `pytest` + `httpx.AsyncClient`.

**Non-Goals:**
- Row-Level Security (RLS) enforcement and `anon`/`service_role` API keys (scheduled for Week 2).
- Object storage upload/download APIs, Realtime WebSockets, Redis job workers, AI NL-to-schema, and the React dashboard (scheduled for Weeks 3-4).
- Separate Kong or PostgREST containers (FastAPI + Nginx in Week 4 handles gateway and REST routing directly).

## Decisions

### 1. Unified FastAPI Backend Instead of Kong + PostgREST + GoTrue
- **Decision:** Implement Auth, Project Provisioning, SQL Execution, and Auto-REST inside one FastAPI service (`backend/`).
- **Rationale:** At 2 hrs/day over 30 days (60 hours total) and a backend-beginner profile, maintaining 1 Python codebase is dramatically faster to learn, debug, and extend than coordinating Go (GoTrue), Haskell (PostgREST), and Lua/Nginx (Kong).
- **Alternatives Considered:** Running official PostgREST + GoTrue containers. Rejected for Week 1 because configuring JWT secret sharing, schema reloading, and cross-container auth hooks adds heavy operational overhead before the core platform exists.

### 2. Schema-per-Tenant Isolation (`project_<uuid_hex>`)
- **Decision:** Store GrepBase platform tables (`users`, `projects`) in `public`, and provision a dedicated PostgreSQL schema (`project_<id>`) for each created project.
- **Rationale:** Gives each project an isolated namespace for arbitrary user-defined tables while sharing a single PostgreSQL instance and a single `asyncpg` connection pool.
- **Alternatives Considered:**
  - *Database-per-tenant:* Requires creating/managing dynamic `asyncpg` pools per project and complicates cross-project platform queries.
  - *Shared schema with `project_id` column:* Breaks down when users create arbitrary custom tables via the SQL Editor.

### 3. `asyncpg` Pool + Alembic Migrations
- **Decision:** Use `asyncpg` directly via a lifespan-managed connection pool (`app.state.db_pool`) for runtime queries and Auto-REST, paired with Alembic (using `psycopg` or `asyncpg` SQLAlchemy URL) for `public` schema migrations.
- **Rationale:** Auto-REST and the SQL Editor execute dynamic, schema-scoped SQL where raw `asyncpg` parameterized queries (`$1`, `$2`) and `SET LOCAL search_path TO project_<id>` are cleaner and faster than an ORM.

### 4. Catalog-Validated Dynamic SQL for Auto-REST
- **Decision:** Before running any Auto-REST query on `{table}`, query `information_schema.columns` for `project_<id>` (cached briefly or fetched per request) to verify the table exists and whitelist allowed column names; quote identifiers safely and pass all values via `$1..$n` parameters.
- **Rationale:** Prevents SQL injection in dynamic table/column names while supporting any table the user creates via the SQL Editor.

### 5. Auth: Argon2 (`pwdlib` / `argon2-cffi`) + JWT (`PyJWT`)
- **Decision:** Hash passwords with Argon2 and sign short-lived access tokens (15 min) + refresh tokens (7 days) with HS256 JWTs.
- **Rationale:** Matches `CODING_STANDARDS.md` security rules and keeps token verification stateless for FastAPI `Depends(get_current_user)`.

## Risks / Trade-offs

- **Risk:** Raw `SET search_path` in a shared `asyncpg` pool can leak across requests if a connection is returned to the pool without resetting.
  -> **Mitigation:** Always acquire a connection, open an explicit `async with conn.transaction():`, and run `SET LOCAL search_path TO ...` inside the transaction so PostgreSQL automatically resets it on commit/rollback.
- **Risk:** Dynamic SQL in Auto-REST could break on tables without an `id` primary key.
  -> **Mitigation:** In Week 1, `PATCH`/`DELETE` by `{row_id}` targets the `id` column (or inspects the primary key column from `information_schema` / `pg_index`) and returns a clear `400` error if no primary key exists.
- **Risk:** `information_schema` lookup on every REST call adds ~1-2ms latency.
  -> **Mitigation:** Acceptable for Week 1; can be cached in Redis in Week 2/3 and invalidated when `/sql` runs DDL.
