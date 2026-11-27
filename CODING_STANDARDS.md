# GrepBase — Coding Standards & AI-Assisted Development Guide

> These standards exist to support development, not slow it down.
> When in doubt, favor clarity, learning, and forward progress.

---

## Table of Contents

1. [Philosophy](#1-philosophy)
2. [Project Structure Conventions](#2-project-structure-conventions)
3. [Backend Standards (Python / FastAPI)](#3-backend-standards-python--fastapi)
4. [Frontend Standards (React / Vite / Tailwind)](#4-frontend-standards-react--vite--tailwind)
5. [Database Standards (PostgreSQL / asyncpg)](#5-database-standards-postgresql--asyncpg)
6. [API Design](#6-api-design)
7. [Error Handling](#7-error-handling)
8. [Testing](#8-testing)
9. [Security Practices](#9-security-practices)
10. [AI-Assisted Development Guide](#10-ai-assisted-development-guide)
11. [Git & PR Conventions](#11-git--pr-conventions)
12. [Docker & Infrastructure](#12-docker--infrastructure)

---

## 1. Philosophy

GrepBase is built on four principles:

| Principle | What it means in practice |
|---|---|
| **Explicit over implicit** | Prefer readable, obvious code over clever shortcuts |
| **Fail loudly** | Raise errors early; never swallow exceptions silently |
| **Test the contract** | Test behaviour (what a function does), not implementation (how) |
| **AI as a collaborator** | Use AI to accelerate, not to replace understanding |

If a decision isn't covered by these standards, ask: *would a new contributor understand this in 5 minutes?* If yes, ship it.

---

## 2. Project Structure Conventions

### File naming

| Context | Convention | Example |
|---|---|---|
| Python modules | `snake_case.py` | `user_service.py` |
| Python classes | `PascalCase` | `class UserService` |
| React components | `PascalCase.tsx` | `TableEditor.tsx` |
| React hooks | `use` prefix, camelCase | `useProject.ts` |
| React pages | `PascalCase.tsx` in `pages/` | `DatabasePage.tsx` |
| CSS / Tailwind | utility-first, no custom classes unless necessary | — |
| Environment vars | `SCREAMING_SNAKE_CASE` | `DATABASE_URL` |
| Docker services | `kebab-case` | `grepbase-api` |

### One responsibility per file

- Each Python module exports **one primary class or service**.
- Each React component is in its own file.
- Do not dump multiple unrelated functions into a `utils.py`. Use domain-specific files (`auth_utils.py`, `db_utils.py`).

### `__init__.py` exports

Only export from `__init__.py` what is intended to be part of a module's public API. Keep it minimal.

---

## 3. Backend Standards (Python / FastAPI)

### Python version and type hints

- Target **Python 3.12+**.
- **All** function signatures must have type hints — parameters and return types.
- Use `from __future__ import annotations` at the top of files with complex forward references.

```python
# ✅ Good
async def get_user(user_id: UUID, db: AsyncSession) -> User:
    ...

# ❌ Bad
async def get_user(user_id, db):
    ...
```

### Async all the way down

GrepBase uses `asyncpg` and async FastAPI. Never call blocking I/O in an async context.

```python
# ✅ Good — asyncpg / SQLAlchemy async
result = await db.execute(select(User).where(User.id == user_id))

# ❌ Bad — synchronous ORM in async route
user = db.query(User).filter(User.id == user_id).first()
```

If you must call a blocking library, use `asyncio.to_thread()`:
```python
result = await asyncio.to_thread(blocking_function, arg)
```

### FastAPI route conventions

- **Routes** live in `backend/api/v1/<resource>.py` (e.g. `tables.py`, `users.py`).
- **Route handlers** are thin — they validate input and delegate to a **service**.
- **Services** in `backend/services/` contain all business logic.
- **Never** put database queries directly in route handlers.

```python
# backend/api/v1/users.py
@router.post("/users", response_model=UserResponse, status_code=201)
async def create_user(payload: UserCreate, service: UserService = Depends(get_user_service)):
    return await service.create(payload)

# backend/services/user_service.py
class UserService:
    async def create(self, payload: UserCreate) -> User:
        # validation, business logic, DB write
        ...
```

### Pydantic models

- Use **Pydantic v2** (`model_config`, `model_validator`, `field_validator`).
- Separate request models (`UserCreate`), response models (`UserResponse`), and DB models.
- Never expose internal DB models directly in API responses.

```python
class UserCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: EmailStr
    password: str = Field(min_length=8)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: str
    created_at: datetime
```

### Configuration

- All config lives in `backend/core/config.py` using `pydantic-settings`.
- Never hardcode secrets, URLs, or ports. Always read from environment variables.
- Provide `.env.example` with every required key (empty values, no real secrets).

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    database_url: PostgresDsn
    secret_key: str
    access_token_expire_minutes: int = 30
```

### Dependency injection

- Use FastAPI's `Depends()` for database sessions, services, and current user.
- Never instantiate services or sessions inside route handlers.

```python
async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)) -> User:
    ...
```

---

## 4. Frontend Standards (React / Vite / Tailwind)

### Component rules

- **Functional components only** — no class components.
- Keep components **small and focused**: if a component exceeds ~150 lines, split it.
- Colocate component-specific types and helpers in the same file or a sibling `*.types.ts`.

```tsx
// ✅ Good — small, focused, typed
interface TableRowProps {
  table: Table;
  onSelect: (id: string) => void;
}

export function TableRow({ table, onSelect }: TableRowProps) {
  return (
    <tr onClick={() => onSelect(table.id)} className="hover:bg-zinc-800 cursor-pointer">
      <td className="px-4 py-2">{table.name}</td>
    </tr>
  );
}
```

### State management

- **Local state** (`useState`, `useReducer`) for component-scoped state.
- **Server state** via **TanStack Query** (`useQuery`, `useMutation`) — do not store API data in Zustand/Context.
- **Global UI state** (sidebar open, active project) via `Context` or a minimal Zustand store.
- Avoid prop drilling beyond 2 levels — lift state or use context.

### Data fetching pattern

All API calls go through `src/lib/api.ts`, which wraps `fetch` with base URL, auth headers, and error handling. Never call `fetch` directly in a component.

```tsx
// src/lib/api.ts
export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> { ... }

// src/hooks/useTables.ts
export function useTables(projectId: string) {
  return useQuery({
    queryKey: ['tables', projectId],
    queryFn: () => apiFetch<Table[]>(`/api/v1/projects/${projectId}/tables`),
  });
}
```

### Tailwind conventions

- Use Tailwind utility classes directly — no inline `style` props unless dynamic values can't be expressed as classes.
- Keep the design system simple: use only the colors, spacing, and typography defined in `tailwind.config.ts`.
- For dark mode: GrepBase defaults to dark. Use `dark:` variants only when supporting both.
- Extract repeated class combos into a component, not a Tailwind `@apply`.

### TypeScript

- **Strict mode on**: `"strict": true` in `tsconfig.json`.
- No `any`. Use `unknown` and narrow it, or define a proper type.
- API response types live in `src/types/api.ts` and must match backend Pydantic response models.

---

## 5. Database Standards (PostgreSQL / asyncpg)

### Migrations

- All schema changes go through **Alembic** migrations in `migrations/`.
- Never alter a production schema manually. Always generate a migration.
- Migration files must be **reversible** (`upgrade` and `downgrade`).
- Name migrations descriptively: `2026_11_28_add_user_sessions_table.py`.

```bash
# Generate a new migration
alembic revision --autogenerate -m "add user sessions table"

# Apply
alembic upgrade head

# Roll back one step
alembic downgrade -1
```

### Query style

- Use **parameterized queries** — never string-format SQL with user input.
- Prefer SQLAlchemy Core for complex queries; use the ORM for simple CRUD.
- For raw asyncpg queries, always use `$1`, `$2`... placeholders.

```python
# ✅ Good — parameterized
await conn.fetch("SELECT * FROM users WHERE email = $1", email)

# ❌ Bad — SQL injection vector
await conn.fetch(f"SELECT * FROM users WHERE email = '{email}'")
```

### Naming conventions

| Object | Convention | Example |
|---|---|---|
| Tables | `snake_case`, plural | `user_sessions` |
| Columns | `snake_case` | `created_at` |
| Primary keys | `id UUID DEFAULT gen_random_uuid()` | — |
| Foreign keys | `<table>_id` | `project_id` |
| Indexes | `idx_<table>_<column>` | `idx_users_email` |
| Constraints | `chk_<table>_<condition>` | `chk_users_email_format` |

### Tenant isolation (planned)

GrepBase plans **schema-per-tenant** isolation (one PostgreSQL schema per project). Keep this in mind:
- Tenant-scoped queries must always specify the schema.
- The `public` schema is reserved for GrepBase platform tables (users, projects, API keys).
- Tenant schemas are named `project_<project_id>`.

---

## 6. API Design

### Versioning

All routes are versioned: `/api/v1/...`. Breaking changes require a new version prefix.

### RESTful resource naming

| Action | Method | Path |
|---|---|---|
| List | `GET` | `/api/v1/projects` |
| Create | `POST` | `/api/v1/projects` |
| Read | `GET` | `/api/v1/projects/{id}` |
| Update (full) | `PUT` | `/api/v1/projects/{id}` |
| Update (partial) | `PATCH` | `/api/v1/projects/{id}` |
| Delete | `DELETE` | `/api/v1/projects/{id}` |
| Sub-resource | `GET` | `/api/v1/projects/{id}/tables` |

### Response envelope

Successful responses return the resource directly (no wrapping):
```json
{ "id": "...", "name": "my_project", "created_at": "..." }
```

Lists return paginated envelopes:
```json
{
  "data": [...],
  "total": 42,
  "page": 1,
  "per_page": 20
}
```

### Error responses

All errors use this shape:
```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Project with id 'abc' not found.",
    "details": {}
  }
}
```

Standard HTTP status codes apply: `400` bad input, `401` unauthenticated, `403` forbidden, `404` not found, `409` conflict, `422` validation error, `500` server error.

---

## 7. Error Handling

### Backend

- Define custom exception classes in `backend/core/exceptions.py`.
- Register global exception handlers in `backend/core/exception_handlers.py`.
- Never let raw `Exception` propagate to the client.
- Log errors with context (user ID, request ID, trace).

```python
# core/exceptions.py
class GrepBaseError(Exception):
    code: str = "INTERNAL_ERROR"
    status_code: int = 500

class NotFoundError(GrepBaseError):
    code = "RESOURCE_NOT_FOUND"
    status_code = 404

class AuthenticationError(GrepBaseError):
    code = "UNAUTHENTICATED"
    status_code = 401
```

### Frontend

- Wrap TanStack Query errors in a consistent `ErrorMessage` component.
- Never show raw error messages to the user — map them to human-readable strings.
- Use toast notifications for transient errors; use inline error states for form validation.

---

## 8. Testing

### Backend — pytest

- Tests live in `backend/tests/`, mirroring the source tree.
- Use `pytest-asyncio` for async tests.
- Use `httpx.AsyncClient` for integration tests against the FastAPI app.
- Mock external services (AI providers, MinIO, SMTP) — never make real network calls in tests.
- Aim for **≥ 80% coverage** on services and route handlers.

```python
# tests/api/test_users.py
async def test_create_user_returns_201(client: AsyncClient):
    response = await client.post("/api/v1/users", json={"email": "a@b.com", "password": "secret123"})
    assert response.status_code == 201
    assert response.json()["email"] == "a@b.com"
```

#### Test categories

| Category | Marker | What it tests |
|---|---|---|
| Unit | `@pytest.mark.unit` | Single function/class in isolation |
| Integration | `@pytest.mark.integration` | Route + service + real DB (test DB) |
| E2E | `@pytest.mark.e2e` | Full stack via HTTP |

Run a category:
```bash
pytest -m unit
pytest -m "not e2e"   # skip slow tests
```

### Frontend — Vitest + Testing Library

- Test hooks with `renderHook`.
- Test pages with `render` + user-event interactions.
- Do not test Tailwind classes — test behaviour, not styling.

### Load testing — Locust

- Locust scripts live in `backend/tests/load/`.
- Run against a staging environment only, never production.

---

## 9. Security Practices

### Never

- ❌ Commit secrets, tokens, or `.env` files
- ❌ Use `DEBUG=true` in production
- ❌ Log passwords, tokens, or PII
- ❌ Trust user-supplied data before validation
- ❌ Disable SSL verification in HTTP clients
- ❌ Expose internal stack traces to API consumers

### Always

- ✅ Validate and sanitize all input with Pydantic
- ✅ Use parameterized SQL queries
- ✅ Hash passwords with Argon2 (never MD5/SHA-1/bcrypt for new code)
- ✅ Set short JWT access token TTLs (15 min); use refresh tokens
- ✅ Apply rate limiting on auth endpoints
- ✅ Set `Secure`, `HttpOnly`, `SameSite=Strict` on cookies
- ✅ Add `Content-Security-Policy` headers via Nginx
- ✅ Run `bandit` and `pip-audit` in CI

### Secrets management

Store secrets in environment variables. Use `.env` for local development (gitignored). For production, use Docker secrets or a secrets manager.

---

## 10. AI-Assisted Development Guide

GrepBase is built *with* AI, and the codebase will increasingly *include* AI features. Here's how to work with AI tools responsibly during development.

### The core principle: AI accelerates, you decide

AI assistants (Antigravity, Copilot, etc.) are fast and often right — but they can confidently produce subtly wrong code, miss your project's conventions, or introduce security issues. **You are responsible for every line you commit.**

---

### When to use AI

| Task | AI effectiveness | Notes |
|---|---|---|
| Boilerplate (routers, models, CRUD) | ✅ Excellent | Always review for conventions |
| Writing tests | ✅ Excellent | Verify test logic, not just coverage |
| SQL query drafting | ✅ Good | Always parameterize; check query plans |
| Debugging error messages | ✅ Good | Provide full stack trace and context |
| Architecture decisions | ⚠️ Use as input | AI doesn't know your constraints |
| Security-sensitive code (auth, crypto) | ⚠️ Review carefully | Verify against OWASP and docs |
| Understanding unfamiliar libraries | ✅ Excellent | Still read the official docs |
| Database schema design | ✅ Good | The AI schema → migration → review loop works well |

---

### Prompting for GrepBase code

Good AI prompts for this project include:

- **Stack context**: *"Using FastAPI, Pydantic v2, asyncpg, PostgreSQL. The project structure is [...]"*
- **Conventions**: *"Follow GrepBase coding standards: typed, async, services separate from routes, Pydantic v2 models."*
- **Scope**: *"Generate only the service class. I will write the route handler and tests separately."*
- **Constraints**: *"This endpoint must enforce RLS — the user can only access rows in their own project schema."*

#### Example prompt template

```
Context: GrepBase backend — FastAPI, Python 3.12, Pydantic v2, asyncpg, PostgreSQL.
Conventions: typed, async, service layer separate from routes.

Task: [describe the specific feature or problem]

Constraints:
- [any security or performance requirements]
- [any existing interfaces this must conform to]

Output: [what you want — just the service class, full route + service + tests, etc.]
```

---

### Reviewing AI-generated code

Before committing AI-generated code, ask:

1. **Does it follow GrepBase conventions?** (async, typed, service layer, Pydantic v2)
2. **Are there hardcoded values?** (secrets, URLs, magic strings)
3. **Is user input validated?** (Pydantic model, not raw `dict`)
4. **Are SQL queries parameterized?**
5. **Are errors handled and surfaced correctly?**
6. **Does it have tests?** (write them if the AI didn't)
7. **Do I actually understand what this code does?**

If you can't answer #7, don't commit until you can.

---

### AI for GrepBase's AI features

GrepBase's AI features (NL → schema, AI policy generation, etc.) will be in `backend/services/ai/`. Standards for that module:

- **Always validate AI output** before executing it. If the AI generates SQL or a schema, run it through a parser/validator before touching the database.
- **Never execute raw AI output** as code or SQL without sanitization and confirmation.
- **Log all AI interactions** (prompt + response, not user data) for debugging and cost tracking.
- **Fail gracefully** when the AI provider is unavailable — always have a non-AI fallback path.
- **Model abstraction**: wrap Gemini and Ollama behind a common `AIProvider` interface so the backend doesn't care which model is running.

```python
# backend/services/ai/provider.py
class AIProvider(Protocol):
    async def generate(self, prompt: str) -> str: ...

class GeminiProvider:
    async def generate(self, prompt: str) -> str: ...

class OllamaProvider:
    async def generate(self, prompt: str) -> str: ...
```

---

### What AI is NOT for

- Approving its own output for production
- Making architecture decisions without your review
- Generating credentials, signing tokens, or handling raw cryptographic operations
- Writing migrations that run on production without human review

---

## 11. Git & PR Conventions

### Branch naming

```
feat/<short-description>      # new feature
fix/<short-description>       # bug fix
chore/<short-description>     # tooling, deps, config
docs/<short-description>      # documentation only
refactor/<short-description>  # no behaviour change
test/<short-description>      # tests only
```

### Commit messages (Conventional Commits)

```
<type>(<scope>): <short summary>

[optional body]
[optional footer]
```

Types: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `perf`, `ci`

Examples:
```
feat(auth): add JWT refresh token endpoint
fix(api): return 404 when project not found instead of 500
chore(deps): upgrade fastapi to 0.115
test(users): add integration tests for user creation
```

### PR rules

- One PR per logical change — keep PRs small and reviewable
- Every PR must include tests for new behaviour
- Link to the relevant issue or feature if one exists
- Self-review your diff before requesting review
- No force-pushes to `main`

### Branch protection

- `main` is protected — no direct commits
- Require at least one approval (once the team grows)
- CI must pass before merge

---

## 12. Docker & Infrastructure

### Service naming

Docker Compose services use `kebab-case`: `grepbase-api`, `grepbase-db`, `grepbase-redis`.

### Environment files

| File | Purpose |
|---|---|
| `.env.example` | Template — committed to repo |
| `.env` | Local secrets — gitignored |
| `.env.test` | Test environment — gitignored |

### Health checks

Every Docker service must define a `healthcheck`. The API service must expose `GET /health` returning `{"status": "ok"}`.

### Volumes

- Use named volumes for persistent data (`postgres_data`, `redis_data`, `storage_data`).
- Never mount the host's source code into production containers.

### Dev vs production compose

- `docker-compose.yml` — production baseline
- `docker-compose.dev.yml` — overrides for local dev (hot reload, exposed ports, debug flags)

```bash
# Dev
docker compose -f docker-compose.yml -f docker-compose.dev.yml up

# Production
docker compose up -d
```

---

## Appendix: Recommended Tools

| Tool | Purpose |
|---|---|
| `ruff` | Python linter and formatter (replaces flake8 + black + isort) |
| `mypy` | Python static type checker |
| `bandit` | Python security linter |
| `pip-audit` | Dependency vulnerability scanner |
| `pytest` + `pytest-asyncio` | Backend testing |
| `httpx` | Async HTTP client for tests |
| `ESLint` + `Prettier` | Frontend linting and formatting |
| `Vitest` | Frontend unit/integration tests |
| `Locust` | Load testing |
| `pre-commit` | Run checks before every commit |

### Recommended `pre-commit` hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.0
    hooks:
      - id: ruff
      - id: ruff-format
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.13.0
    hooks:
      - id: mypy
  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.10
    hooks:
      - id: bandit
        args: ["-r", "backend/"]
```

---

*Last updated: 2026-11-28 — GrepBase v0.1 (pre-alpha)*
