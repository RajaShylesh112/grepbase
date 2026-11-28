# Design

## Context

See [proposal.md](./proposal.md) for motivation and scope. All backend APIs from Weeks 1-3 are live and tested (`40 passed`). Frontend code must follow `CODING_STANDARDS.md` Section 4: functional components only, strict TypeScript (`"strict": true`, no `any`), TanStack Query for server state, centralized `src/lib/api.ts` (`apiFetch`), Tailwind CSS dark theme, and Vitest + Testing Library tests.

## Goals / Non-Goals

**Goals:**
- Deliver a clean, fast, dark-themed Supabase-inspired Studio covering all 11 pages in `README.md`.
- Keep components modular (`src/pages/`, `src/components/`, `src/hooks/`, `src/lib/api.ts`, `src/types/api.ts`).
- Put both the frontend and backend behind a single Nginx reverse proxy (`grepbase-nginx`) in Docker Compose so there are zero CORS issues in production/self-hosted mode.

**Non-Goals:**
- Visual drag-and-drop ER diagram canvas (the Database page focuses on table/column inspection, row browsing/inserting, and RLS policy management).
- Prometheus/Grafana dashboards (deferred to Month 2 observability polish).

## Decisions

### 1. Vite + React 18 + TypeScript + TanStack Query + React Router
- **Decision:** Use `pnpm` with Vite, React 18, Tailwind CSS v3/v4, `@tanstack/react-query`, `react-router-dom`, and `lucide-react` icons.
- **Rationale:** Matches `README.md` and `CODING_STANDARDS.md` directly and builds in seconds inside Docker.

### 2. Centralized `apiFetch<T>` + `AuthContext`
- **Decision:** Store JWT `access_token` / `refresh_token` and active `projectId` in `localStorage` via a lightweight React Context (`AuthContext`), and route all API calls through `apiFetch<T>(path, init)` in `src/lib/api.ts`.
- **Rationale:** Prevents token/fetch boilerplate across 11 pages and surfaces `{"error": {"message"}}` consistently.

### 3. Nginx Single-Origin Gateway + Dev CORS
- **Decision:** `infra/nginx/nginx.conf` proxies `/api/` and `/health` to `http://grepbase-api:8000` (with `Upgrade` / `Connection "upgrade"` for WebSockets) and serves the built React SPA (`try_files $uri /index.html`) at `/`. Also enable `CORSMiddleware` in `backend/app/main.py` for `http://localhost:5173` and `http://localhost:3000` during `pnpm dev`.

## Risks / Trade-offs

- **Risk:** `pnpm install` on Windows inside the sandbox requires `BypassSandbox: true` per workspace rules.
  -> **Mitigation:** Run `pnpm install` / `pnpm add` with `BypassSandbox: true`, and `pnpm test` / `pnpm build` inside the sandbox.
