# Tasks

## 1. Platform Activity Logs & Migration `0003`

- [x] 1.1 Implement Alembic migration `0003_jobs_functions_logs` (`public.jobs`, `public.cron_jobs`, `public.functions`, `public.function_secrets`, `public.activity_logs`) and `LogService` + `backend/app/api/v1/logs.py` (`GET /api/v1/projects/{id}/logs` with optional `category` filter), verified by `alembic upgrade head` and `pytest backend/tests/api/test_logs.py` passing.

## 2. Background Job Queues, Cron & Worker Service

- [x] 2.1 Implement Redis-backed job queues, retry tracking, scheduled cron CRUD (`backend/app/models/jobs.py`, `backend/app/services/job_service.py`, `backend/app/api/v1/jobs.py` exposing `POST/GET /api/v1/projects/{id}/jobs`, `GET /api/v1/projects/{id}/jobs/{job_id}`, `POST/GET/DELETE /api/v1/projects/{id}/cron`), and the standalone worker (`backend/app/workers/job_worker.py` + `grepbase-worker` in `docker-compose.yml` and `docker-compose.dev.yml`), verified by `pytest backend/tests/api/test_jobs.py` passing for enqueueing, retry increments, and cron CRUD.

## 3. Serverless Python Functions & Secrets

- [x] 3.1 Implement HTTP-triggered Python function deployment, secret management, and timeout-enforced subprocess invocation (`backend/app/models/functions.py`, `backend/app/services/function_service.py`, `backend/app/api/v1/functions.py` exposing `POST/GET /api/v1/projects/{id}/functions`, `DELETE /api/v1/projects/{id}/functions/{name}`, `PUT/GET /api/v1/projects/{id}/functions/secrets`, and `POST /api/v1/projects/{id}/functions/{name}/invoke`), verified by `pytest backend/tests/api/test_functions.py` passing for syntax validation, secret masking, invocation output, and `504 FUNCTION_TIMEOUT`.

## 4. GrepBase AI Assistant (Gemini / Ollama)

- [x] 4.1 Add `AIProvider` settings (`AI_PROVIDER`, `GEMINI_API_KEY`, `OLLAMA_BASE_URL`, `AI_MODEL`) to `Settings` and `.env.example`, implement `AIProvider` (`GeminiProvider` + `OllamaProvider` in `backend/app/services/ai/provider.py`), SQL DDL validator, and `AIService` + `backend/app/api/v1/ai.py` (`POST /api/v1/projects/{id}/ai/schema`, `POST /api/v1/projects/{id}/ai/rls`, `POST /api/v1/projects/{id}/ai/optimize` with `EXPLAIN (FORMAT JSON)`), verified by `pytest backend/tests/api/test_ai.py` passing for provider unavailability (`503`), DDL validation/rejection of destructive SQL, RLS drafting, and query optimization.
