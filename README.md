# GrepBase

> *"It works on my machine. Now it works on yours too."*

**GrepBase** is an open-source, self-hosted, AI-assisted Backend-as-a-Service (BaaS) platform inspired by Supabase. Spin it up with Docker Compose and get a full backend — databases, auto-generated APIs, authentication, file storage, realtime subscriptions, background jobs, and an AI assistant — all behind a clean web dashboard.

---

## Why GrepBase?

Most BaaS platforms are either closed-source, expensive at scale, or strip you of control the moment your project grows. GrepBase is different:

- **Self-hosted** — your data stays on your infrastructure
- **Open-source** — inspect, fork, and extend everything
- **AI-native** — schema design, query optimization, and policy generation built in
- **Supabase-inspired** — familiar model, no vendor lock-in

---

## Features

### ✅ Month 1 Scope (MVP)

| Feature | Status |
|---|---|
| Project-specific PostgreSQL databases | 🔲 Planned |
| Dynamic REST API generation | 🔲 Planned |
| Email/password authentication (JWT + Argon2) | 🔲 Planned |
| Row-level security (RLS) policies | 🔲 Planned |
| Background job queues | 🔲 Planned |
| Web dashboard (React + Vite + Tailwind) | 🔲 Planned |
| AI: Natural language → database schema | 🔲 Planned |
| Docker Compose deployment | 🔲 Planned |

### 🗺️ Long-term Roadmap

<details>
<summary>120-feature backlog (click to expand)</summary>

**1. Database** — Table editor, SQL editor, visual schema designer, relationships, triggers, extensions, connection pooling, backups, PITR, read replicas, branching, migrations, CSV import/export, foreign data wrappers, webhooks

**2. Authentication & Security** — Social OAuth, magic links, phone OTP, MFA, JWT sessions, user management, RLS, RBAC, API keys, password recovery, custom email templates, CAPTCHA, Enterprise SSO/SAML, auth hooks, secret management, IP restrictions, SSL, wallet auth, user impersonation

**3. Automatic APIs** — REST, GraphQL, CRUD, filtering, sorting, pagination, relationship queries, RPC, API gateway, documentation, rate limiting

**4. Object Storage** — Buckets, uploads/downloads, public/private access, signed URLs, file policies, resumable uploads, S3-compatible API, image transformations, CDN, cache invalidation

**5. Realtime** — WebSocket connections, PostgreSQL change subscriptions, broadcast messaging, presence tracking, channel authorization, message replay, database-triggered broadcasting

**6. Serverless Functions** — HTTP-triggered functions, deployment, env vars, secrets, execution logs, regional execution, persistent storage, request middleware

**7. Background Processing** — Cron jobs, persistent message queues, background workers, job monitoring, retry mechanisms

**8. AI & Vector Search** — Vector embeddings, similarity search, auto-embedding, vector storage, external AI providers, DB assistant, MCP server, agent skills

**9. Platform & Developer Tools** — Organizations, team permissions, usage reports, metrics, logs, log export, security advisor, performance advisor, custom domains, CLI, JS/Python/Flutter/Swift SDKs, Terraform, local dev, analytics, private networking

**10. GrepBase Exclusive AI Features** — NL to schema, AI-generated access policies, AI query optimization, AI log analysis, backend config generation, NL API testing, schema relationship suggestions, AI-assisted migration planning

</details>

---

## Tech Stack

| Component | Technology |
|---|---|
| Backend | Python 3.12+, FastAPI |
| Frontend | React 18, Vite, Tailwind CSS |
| Database | PostgreSQL 16 |
| DB Driver | asyncpg |
| Caching | Redis |
| Auth | JWT, Argon2 |
| Background jobs | Custom Python workers |
| Realtime | WebSockets, SSE |
| Object storage | Local filesystem / MinIO |
| AI | Gemini API / Ollama |
| Reverse proxy | Nginx |
| Monitoring | Prometheus, Grafana |
| Testing | pytest, Locust |
| Deployment | Docker Compose |
| CI/CD | GitHub Actions |

---

## Project Structure

```
grepbase/
├── backend/              # FastAPI application
│   ├── api/              # Route handlers
│   ├── core/             # Config, security, DB engine
│   ├── models/           # SQLAlchemy / Pydantic models
│   ├── services/         # Business logic
│   ├── workers/          # Background job workers
│   └── tests/            # pytest test suite
├── frontend/             # React + Vite dashboard
│   ├── src/
│   │   ├── pages/        # Route-level page components
│   │   ├── components/   # Shared UI components
│   │   ├── hooks/        # Custom React hooks
│   │   └── lib/          # API clients, utils
│   └── public/
├── infra/                # Docker, Nginx, Prometheus configs
│   ├── docker/
│   ├── nginx/
│   └── monitoring/
├── migrations/           # Alembic database migrations
├── docs/                 # Architecture decisions, API reference
├── .github/workflows/    # CI/CD pipelines
├── docker-compose.yml
├── docker-compose.dev.yml
├── CODING_STANDARDS.md
└── README.md
```

---

## Getting Started

### Prerequisites

- Docker 24+ and Docker Compose v2
- Git

### Quick start

```bash
git clone https://github.com/YOUR_USERNAME/grepbase.git
cd grepbase
cp .env.example .env          # fill in your secrets
docker compose up -d
```

Dashboard → http://localhost:3000  
API → http://localhost:8000  
API docs → http://localhost:8000/docs

---

## Development

```bash
# Backend (with hot reload)
cd backend
python -m venv .venv && source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements-dev.txt
uvicorn app.main:app --reload

# Frontend (with HMR)
cd frontend
pnpm install
pnpm dev
```

Run tests:
```bash
cd backend && pytest
```

---

## Contributing

Contributions are welcome. Please read [CODING_STANDARDS.md](./CODING_STANDARDS.md) before opening a PR.

1. Fork the repo and create a feature branch (`git checkout -b feat/your-feature`)
2. Write tests for new behaviour
3. Open a pull request with a clear description

---

## License

MIT © GrepBase Contributors
