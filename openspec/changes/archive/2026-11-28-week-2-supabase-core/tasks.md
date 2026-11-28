# Tasks

## 1. Project API Keys & `apikey` Auth Context (Supabase Keys + DB Role)

- [x] 1.1 Implement Alembic migration `0002_api_keys_and_storage` (`public.api_keys`, `public.storage_buckets`, and non-superuser role `grepbase_authenticated`), update `ProjectService.create_project` to auto-provision `anon` and `service_role` keys + default schema privileges, and implement `ApiKeyService` + `backend/app/api/v1/api_keys.py` (`GET /api/v1/projects/{id}/keys`, `POST /api/v1/projects/{id}/keys/{key_id}/rotate`, `DELETE /api/v1/projects/{id}/keys/{key_id}`) plus `get_project_context` dependency supporting `apikey` header + optional user JWT (with Redis hash caching), verified by `alembic upgrade head` and `pytest backend/tests/api/test_api_keys.py` passing.

## 2. Row-Level Security (RLS) Engine & Policy Management

- [x] 2.1 Implement PostgreSQL RLS management and per-transaction claim injection (`backend/app/models/rls.py`, `backend/app/services/rls_service.py`, `backend/app/api/v1/rls.py` exposing `POST /api/v1/projects/{id}/tables/{table}/rls`, `GET/POST/DELETE /api/v1/projects/{id}/tables/{table}/policies`), and wire `SET LOCAL ROLE grepbase_authenticated`, `app.current_user_id`, and `app.current_role` into tenant transactions in `RestService` for `anon`/user requests while bypassing RLS for `service_role`, verified by `pytest backend/tests/api/test_rls.py` passing and live PostgreSQL RLS isolation checks.

## 3. PostgREST Querying & Remote Procedure Calls (RPC)

- [x] 3.1 Upgrade `RestService` and `backend/app/api/v1/rest.py` to accept `get_project_context` (`apikey` or owner JWT), support PostgREST-style query operators (`eq`, `neq`, `gt`, `lt`, `gte`, `lte`, `ilike`), `order=<col>.asc|desc`, and `select=col1,col2` with strict `information_schema` column allowlisting, and add `POST /api/v1/projects/{id}/rpc/{fn}` validating routine existence in `information_schema.routines`, verified by `pytest backend/tests/api/test_rest.py` passing for filters, sorting, projection, invalid operators, and RPC calls.

## 4. Object Storage Service (S3 / RustFS Buckets & Presigned URLs)

- [x] 4.1 Add `boto3` to `backend/pyproject.toml` and `MINIO_*` settings to `Settings`, implement `StorageService` (`backend/app/services/storage_service.py`) and `backend/app/api/v1/storage.py` (`POST/GET/DELETE /api/v1/projects/{id}/storage/buckets`, `POST/GET/DELETE /api/v1/projects/{id}/storage/buckets/{bucket}/objects/{path:path}`, `POST /api/v1/projects/{id}/storage/buckets/{bucket}/sign/{path:path}`) enforcing public vs private bucket access and generating presigned URLs against RustFS (`grepbase-minio:9000`), verified by `pytest backend/tests/api/test_storage.py` passing and live upload/download/presign smoke check.

## 5. Realtime WebSocket Engine (PostgreSQL `LISTEN/NOTIFY` + Broadcast)

- [x] 5.1 Implement `RealtimeManager` and background `asyncpg` `LISTEN grepbase_realtime` listener in `app/main.py` lifespan, add `POST /api/v1/projects/{id}/tables/{table}/realtime` to install/remove `AFTER INSERT OR UPDATE OR DELETE` `pg_notify` triggers on tenant tables, and expose WebSocket `/api/v1/projects/{id}/realtime` (`backend/app/api/v1/realtime.py`) supporting `postgres_changes` subscriptions and ephemeral `broadcast` channel messages, verified by `pytest backend/tests/api/test_realtime.py` passing and a live WebSocket change-streaming test.
