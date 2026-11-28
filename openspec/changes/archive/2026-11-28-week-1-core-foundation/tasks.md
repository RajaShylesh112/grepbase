# Tasks

## 1. Platform Infrastructure & FastAPI Runtime (Docker + Postgres + Redis + MinIO)

- [x] 1.1 Build the complete self-hosted runtime and FastAPI skeleton (`docker-compose.yml`, `docker-compose.dev.yml`, `.env.example`, `backend/Dockerfile`, `backend/pyproject.toml`, `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/core/db.py`, `backend/app/core/exceptions.py`, `backend/app/core/exception_handlers.py`, `migrations/` with Alembic initial `users` and `projects` tables, and `GET /health` checking PostgreSQL + Redis), and verify with `docker compose up -d`, `alembic upgrade head`, `curl http://localhost:8000/health` returning `200 {"status": "ok"}`, and a `pytest` health-check integration test passing.

## 2. Authentication Service (Supabase GoTrue Equivalent)

- [x] 2.1 Implement the complete user authentication vertical slice (`backend/app/models/auth.py`, `backend/app/core/security.py` with Argon2 hashing and HS256 JWT access/refresh signing, `backend/app/services/auth_service.py`, `backend/app/api/v1/auth.py` with `POST /api/v1/auth/signup`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `GET /api/v1/auth/me`, and `get_current_user` FastAPI dependency), plus `backend/tests/api/test_auth.py` covering signup, duplicate email `409`, login, invalid credentials `401`, refresh, and `/me`, verified by `pytest backend/tests/api/test_auth.py` passing.

## 3. Project Provisioning & SQL Editor (Supabase Control Plane + Studio SQL)

- [x] 3.1 Implement multi-tenant project lifecycle and tenant-scoped SQL execution (`backend/app/models/projects.py`, `backend/app/services/project_service.py` creating/dropping `project_<id>` PostgreSQL schemas and executing transaction-scoped SQL via `SET LOCAL search_path`, and `backend/app/api/v1/projects.py` exposing `POST /api/v1/projects`, `GET /api/v1/projects`, `GET /api/v1/projects/{id}`, `DELETE /api/v1/projects/{id}`, and `POST /api/v1/projects/{id}/sql` with owner-only `403` enforcement), plus `backend/tests/api/test_projects.py` verifying schema creation, isolation, SQL table creation, error handling, and cascade deletion via `pytest backend/tests/api/test_projects.py`.

## 4. Automatic REST API Engine (Supabase PostgREST Equivalent)

- [x] 4.1 Implement catalog-driven Auto-REST CRUD and table discovery (`backend/app/models/rest.py`, `backend/app/services/rest_service.py` using `information_schema` inspection, identifier allowlisting, and parameterized `asyncpg` queries, and `backend/app/api/v1/rest.py` exposing `GET /api/v1/projects/{id}/tables`, `GET /api/v1/projects/{id}/rest/{table}`, `POST /api/v1/projects/{id}/rest/{table}`, `PATCH /api/v1/projects/{id}/rest/{table}/{row_id}`, and `DELETE /api/v1/projects/{id}/rest/{table}/{row_id}`), plus `backend/tests/api/test_rest.py` verifying dynamic table creation -> CRUD round-trip, `404` on unknown tables/rows, and SQL-injection rejection via `pytest backend/tests/api/test_rest.py`.
