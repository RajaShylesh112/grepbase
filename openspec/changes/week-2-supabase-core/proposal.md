# Proposal

## Why

Week 1 established GrepBase's core runtime, user auth, schema-per-tenant projects, and basic CRUD. Because AI-assisted development compresses multi-day tasks into a single session, Week 2 can ambitiously deliver the remaining core Supabase backend pillars together: project API keys, PostgreSQL Row-Level Security (RLS), PostgREST-style filtering/sorting/RPC, S3 object storage, and WebSocket realtime subscriptions.

## What Changes

- Add project-scoped `anon` and `service_role` API keys stored in `public.api_keys` (hashed at rest, rotatable, revocable) and accept `apikey` headers on tenant data endpoints.
- Add PostgreSQL Row-Level Security (RLS) management endpoints (`enable/disable RLS`, `create/list/drop` policies) and inject per-request user/role context (`SET LOCAL`) inside tenant database transactions.
- Upgrade `auto-rest-api` with PostgREST-style query operators (`eq`, `neq`, `gt`, `lt`, `ilike`), `order`, `select` column projection, and PostgreSQL function execution (`POST /api/v1/projects/{id}/rpc/{fn}`).
- Add S3-compatible Object Storage APIs backed by the existing `grepbase-minio` (RustFS) container: bucket creation/listing, public/private access control, file upload/download, and presigned URLs.
- Add a Realtime WebSocket engine (`/api/v1/projects/{id}/realtime`) backed by PostgreSQL `LISTEN/NOTIFY` triggers to stream live row changes (`INSERT`, `UPDATE`, `DELETE`) and broadcast messages to subscribed clients.

## Capabilities

### New Capabilities
- `api-keys`: Project-scoped `anon` and `service_role` API key generation, verification, rotation, and revocation.
- `row-level-security`: PostgreSQL RLS policy management for tenant tables and per-transaction JWT/role claim enforcement.
- `object-storage`: S3-compatible bucket and file storage operations with public/private buckets and presigned URLs.
- `realtime-engine`: WebSocket channel subscriptions streaming live PostgreSQL table changes via `LISTEN/NOTIFY` and client broadcasts.

### Modified Capabilities
- `auto-rest-api`: Add query filtering, sorting, column projection, RPC calls, and API-key/RLS-aware authorization.

## Impact

- Adds Alembic migration `0002_api_keys_and_storage` (`public.api_keys`, `public.storage_buckets`).
- Adds `boto3` (or `aioboto3` / S3 client) dependency to `backend/pyproject.toml`.
- Adds new services and routers under `backend/app/services/` and `backend/app/api/v1/` (`api_keys.py`, `rls.py`, `storage.py`, `realtime.py`), plus upgrades `rest_service.py` and `project_service.py`.
- Adds integration/API test suites under `backend/tests/api/` for all 5 capabilities.
