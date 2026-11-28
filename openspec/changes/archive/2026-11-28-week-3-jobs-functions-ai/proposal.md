# Proposal

## Why

Weeks 1 and 2 delivered GrepBase's database provisioning, auth, API keys, Row-Level Security, Auto-REST/RPC, S3 Object Storage, and Realtime WebSockets. To complete the backend feature set before building the React Studio Dashboard in Week 4, GrepBase now needs background job queues/cron, HTTP-triggered serverless Python functions, project activity logs, and its signature AI Assistant (natural language to validated SQL schema, AI RLS policy generation, and AI query optimization).

## What Changes

- Add Redis-backed persistent background job queues, automatic retry tracking, scheduled cron jobs, and a dedicated Python worker service (`grepbase-worker` in Docker Compose).
- Add HTTP-triggered serverless Python functions (`deploy`, `list`, `delete`, `invoke`) with project-scoped environment secrets and execution logs.
- Add a unified `AIProvider` abstraction (`GeminiProvider` and `OllamaProvider`) powering:
  - Natural language to validated PostgreSQL schema (`POST /api/v1/projects/{id}/ai/schema`)
  - Natural language to PostgreSQL RLS policy (`POST /api/v1/projects/{id}/ai/rls`)
  - Query plan analysis & optimization (`POST /api/v1/projects/{id}/ai/optimize`)
- Add project activity & execution logs (`GET /api/v1/projects/{id}/logs`) for SQL, functions, and background jobs.

## Capabilities

### New Capabilities
- `background-jobs`: Persistent Redis-backed job queues, retry handling, scheduled cron jobs, and background worker execution.
- `serverless-functions`: Custom HTTP-triggered Python backend functions with isolated execution, per-project secrets, and invocation logs.
- `ai-assistant`: Pluggable Gemini/Ollama AI assistant for natural-language-to-validated-schema, AI RLS policy generation, and `EXPLAIN`-backed query optimization.
- `platform-logs`: Unified project activity and execution log ingestion and querying for SQL, functions, and jobs.

### Modified Capabilities

## Impact

- Adds Alembic migration `0003_jobs_functions_logs` (`public.jobs`, `public.cron_jobs`, `public.functions`, `public.function_secrets`, `public.activity_logs`).
- Adds `grepbase-worker` service to `docker-compose.yml` and `docker-compose.dev.yml`.
- Adds AI provider configuration (`AI_PROVIDER`, `GEMINI_API_KEY`, `OLLAMA_BASE_URL`, `AI_MODEL`) to `Settings` and `.env.example`.
- Adds new services, worker, and API v1 routers under `backend/app/` with corresponding `pytest` suites under `backend/tests/`.
