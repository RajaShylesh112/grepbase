# Design

## Context

See [proposal.md](./proposal.md) for motivation and scope. Week 1 delivered the Docker Compose stack (`postgres`, `redis`, `grepbase-minio` running RustFS on ports 9000/9001, `grepbase-api`), `public.users`, `public.projects`, `project_<id>` schema isolation, and basic Auto-REST CRUD.

## Goals / Non-Goals

**Goals:**
- Support Supabase-style client authentication via `apikey` (`anon` / `service_role`) + optional user `Bearer` JWT on `/rest`, `/rpc`, `/storage`, and `/realtime`.
- Enforce real PostgreSQL RLS policies on `project_<id>` tables without leaking `SET LOCAL` state across `asyncpg` pool connections.
- Upgrade Auto-REST with PostgREST-style query operators (`eq`, `neq`, `gt`, `lt`, `ilike`), `order`, `select`, and `POST /rpc/{fn}`.
- Provide S3-compatible object storage backed by RustFS (`grepbase-minio:9000`).
- Stream live PostgreSQL table changes (`INSERT`/`UPDATE`/`DELETE`) over WebSockets using `LISTEN/NOTIFY`.

**Non-Goals:**
- Social OAuth providers, MFA, Magic Links, and Phone OTP (deferred to Week 3/4).
- Image transformations (`imgproxy`) and resumable TUS uploads (deferred to Month 2).
- Edge Functions and Background Cron Workers (scheduled for Week 3 alongside Dashboard).

## Decisions

### 1. API Keys Stored Hashed in `public.api_keys`
- **Decision:** Generate `gb_anon_<random>` and `gb_service_<random>` tokens using `secrets.token_urlsafe(32)`, store only `SHA-256(key)` + 12-char prefix in `public.api_keys`, and validate incoming `apikey` headers via hash lookup (cached in Redis for 60s).
- **Rationale:** Matches production secret hygiene — database leaks cannot expose active keys.

### 2. Real PostgreSQL RLS via Dedicated Non-Superuser Role (`grepbase_authenticated`)
- **Decision:** In PostgreSQL, table owners and superusers bypass RLS by default unless `FORCE ROW LEVEL SECURITY` is set or queries run as a non-superuser role. Alembic migration `0002` creates a `NOLOGIN` role `grepbase_authenticated` granted usage on tenant schemas. Inside `async with conn.transaction():`, `anon` / user-JWT requests execute `SET LOCAL ROLE grepbase_authenticated` + `SET LOCAL app.current_user_id = ...` + `SET LOCAL app.current_role = ...`, whereas `service_role` runs with full privileges.
- **Rationale:** Uses PostgreSQL's native RLS engine rather than reimplementing policy evaluation in Python.

### 3. Safe PostgREST Query & RPC Layer
- **Decision:** Parse query parameters matching `column=op.value` where `op` is strictly in `{"eq", "neq", "gt", "lt", "gte", "lte", "ilike"}`, `order=col.asc|desc`, and `select=col1,col2`. Every column name is validated against `information_schema.columns` before quoting; all filter values are bound as `$1..$n` parameters. RPC calls (`POST /rpc/{fn}`) verify the function exists in `information_schema.routines` for `project_<id>`.

### 4. Object Storage via `boto3` S3 Client Wrapped in `asyncio.to_thread`
- **Decision:** Use `boto3` configured with `endpoint_url=settings.minio_endpoint` (RustFS) and `asyncio.to_thread` for S3 calls, while storing bucket metadata (`public` flag, owner, project_id) in `public.storage_buckets`.
- **Rationale:** `boto3` is battle-tested with RustFS/MinIO S3 APIs and generates standard SigV4 presigned URLs cleanly without extra async-AWS dependency quirks.

### 5. Realtime via Dedicated `asyncpg` Listener Connection + In-Process Pub/Sub
- **Decision:** Maintain a background `asyncpg` connection in `lifespan` that runs `LISTEN grepbase_realtime`, paired with an in-process connection manager mapping `(project_id, table)` to connected WebSocket clients. Enabling realtime on a table installs a lightweight PL/pgSQL trigger calling `pg_notify('grepbase_realtime', json_build_object(...)::text)`.
- **Rationale:** Zero extra infrastructure (no Elixir/Phoenix container) while delivering genuine PostgreSQL change-data-capture in <150 lines of Python.

## Risks / Trade-offs

- **Risk:** `pg_notify` payloads have an 8,000-byte limit in PostgreSQL.
  -> **Mitigation:** Emit row primary key + operation + changed column summary (or compact row JSON truncated safely) in the trigger payload.
- **Risk:** `SET LOCAL ROLE` requires `grepbase_authenticated` to have `USAGE, SELECT, INSERT, UPDATE, DELETE` on newly created tables in `project_<id>`.
  -> **Mitigation:** Set `ALTER DEFAULT PRIVILEGES IN SCHEMA project_<id> GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO grepbase_authenticated` at project creation and when enabling RLS.
