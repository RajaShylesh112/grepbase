# Design

## Context

See [proposal.md](./proposal.md) for motivation and scope. Weeks 1-2 established `public.users`, `public.projects`, `public.api_keys`, `public.storage_buckets`, RLS, Auto-REST/RPC, Object Storage, and Realtime WebSockets. Week 3 completes the backend platform (jobs/cron, serverless functions, activity logs, and AI assistant) so Week 4 can focus on the React Studio Dashboard and Nginx.

## Goals / Non-Goals

**Goals:**
- Persistent Redis-backed job queue (`LPUSH` / `BRPOP`) with PostgreSQL state tracking (`public.jobs`), retry backoff, and a standalone worker entrypoint (`python -m app.workers.job_worker`).
- Safe, timeout-enforced Python function execution using isolated `asyncio.create_subprocess_exec` with `ast.parse` syntax validation at deploy time.
- Clean `AIProvider` protocol (`GeminiProvider` via `httpx` + `OllamaProvider` via `httpx`) with strict SQL validation before any AI-generated DDL touches `project_<id>`.
- Lightweight `LogService` writing to `public.activity_logs` for SQL, function, and job events.

**Non-Goals:**
- Deno/V8 isolate runtime for TypeScript Edge Functions (GrepBase uses Python functions in Month 1).
- Multi-container Firecracker/gVisor sandboxing (subprocess + timeout + clean env is sufficient for self-hosted Month 1).
- Vector embeddings / pgvector RAG (deferred to Month 2).

## Decisions

### 1. Redis List Queue + PostgreSQL Job Table
- **Decision:** Store durable job records in `public.jobs` and push job IDs to a Redis list (`grepbase:jobs:queue`). The worker pops IDs with `BRPOP`, marks `running`, executes built-in handlers (e.g. `http_webhook`, `sql_task`, `noop`), and updates `completed` or retries up to `max_attempts`.
- **Rationale:** Zero extra broker dependencies (no Celery/RabbitMQ) while keeping full durability in Postgres and fast wakeup via Redis.

### 2. Subprocess Execution for Serverless Python Functions
- **Decision:** Validate deployed code with `ast.parse` on deploy, store it in `public.functions`, and on `invoke` run a small runner script via `asyncio.create_subprocess_exec(sys.executable, ...)` with a 5-second timeout, passing `event` and `env` (project secrets) via stdin JSON and reading stdout JSON.
- **Rationale:** Prevents a slow or crashing user function from blocking or crashing the main FastAPI event loop.

### 3. `AIProvider` Protocol + SQL Guardrails
- **Decision:** Implement `AIProvider` in `backend/app/services/ai/provider.py` with `GeminiProvider` (Gemini REST API via `httpx`) and `OllamaProvider` (local Ollama `/api/generate` via `httpx`). For `ai/schema`, parse/check that generated SQL contains only safe DDL (`CREATE TABLE`, `CREATE INDEX`, `ALTER TABLE ... ADD CONSTRAINT`) and reject `DROP DATABASE`, `DROP SCHEMA`, or `COPY` before optional execution inside a `SET LOCAL search_path` transaction.
- **Rationale:** Follows `CODING_STANDARDS.md` Section 10 ("Always validate AI output before executing it").

## Risks / Trade-offs

- **Risk:** Subprocess Python functions share the host container's Python packages.
  -> **Mitigation:** Document as single-tenant/trusted-developer self-hosted runtime for Month 1; container/nsjail isolation can be added in Month 2.
- **Risk:** AI provider API keys may not be configured in local tests/dev.
  -> **Mitigation:** Return `503 AI_PROVIDER_UNAVAILABLE` gracefully and mock `AIProvider` in unit tests.
