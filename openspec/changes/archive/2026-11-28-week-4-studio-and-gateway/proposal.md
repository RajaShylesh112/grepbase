# Proposal

## Why

GrepBase now has a complete self-hosted BaaS backend (database provisioning, auth, API keys, RLS, Auto-REST/RPC, S3 storage, Realtime WebSockets, jobs/cron, serverless Python functions, logs, and AI assistant), but developers currently have to interact with it via raw HTTP calls. Week 4 delivers the React + Vite + Tailwind Studio Dashboard (all 11 pages from `README.md`) and the Nginx reverse proxy gateway so the entire platform runs behind a single self-hosted URL.

## What Changes

- Scaffold the `frontend/` application (React 18, TypeScript strict mode, Vite, Tailwind CSS, TanStack Query, React Router) following `CODING_STANDARDS.md`.
- Implement authentication, project switcher, and all 11 Studio pages (`Overview`, `Database`, `SQL Editor`, `Authentication`, `Storage`, `Realtime`, `Functions`, `Jobs`, `Logs`, `AI Assistant`, `Settings`).
- Add `Vitest` + `@testing-library/react` tests covering auth flow, `apiFetch` client, and core Studio pages.
- Add `infra/nginx/nginx.conf`, `frontend/Dockerfile`, and wire `grepbase-frontend` + `grepbase-nginx` into `docker-compose.yml` and `docker-compose.dev.yml` with WebSocket upgrade support and CORS/proxy routing.

## Capabilities

### New Capabilities
- `studio-dashboard`: Self-hosted React + Vite + Tailwind web dashboard covering all 11 GrepBase management pages.
- `reverse-proxy-gateway`: Nginx single-entry reverse proxy routing dashboard traffic and API/WebSocket requests across Docker Compose services.

### Modified Capabilities

## Impact

- Creates `frontend/` (Vite app, `src/lib/api.ts`, `src/hooks/`, `src/pages/`, `src/components/`, `src/types/api.ts`, `Dockerfile`, and Vitest tests).
- Creates `infra/nginx/nginx.conf` and adds `grepbase-frontend` and `grepbase-nginx` services to `docker-compose.yml` and `docker-compose.dev.yml`.
- Updates `backend/app/main.py` with CORS middleware for local Vite dev (`http://localhost:5173` / `http://localhost:3000`).
