# Tasks

## 1. Frontend Foundation, Auth & Core Data Pages

- [x] 1.1 Scaffold `frontend/` (Vite + React 18 + strict TypeScript + Tailwind CSS + TanStack Query + React Router + Vitest), add `CORSMiddleware` to `backend/app/main.py`, implement `src/lib/api.ts` (`apiFetch`), `src/types/api.ts`, `src/hooks/useAuth.tsx`, sidebar `Layout`, and pages `LoginPage`, `OverviewPage`, `DatabasePage` (tables, rows, RLS policies), `SqlEditorPage`, `AuthenticationPage` (user + API keys), and `SettingsPage`, verified by `pnpm test` and `pnpm build` passing.

## 2. Platform Feature Pages (Storage, Realtime, Functions, Jobs, Logs, AI)

- [x] 2.1 Implement the remaining 6 Studio pages (`StoragePage`, `RealtimePage`, `FunctionsPage`, `JobsPage`, `LogsPage`, `AiAssistantPage`) wired to `/storage`, `/realtime` WebSocket, `/functions`, `/jobs` + `/cron`, `/logs`, and `/ai/*` endpoints, plus Vitest component tests for `apiFetch` error handling and Studio navigation, verified by `pnpm test` and `pnpm build` passing.

## 3. Nginx Reverse Proxy & Full-Stack Docker Compose

- [x] 3.1 Create `frontend/Dockerfile`, `infra/nginx/nginx.conf` (routing `/` to `grepbase-frontend`, `/api/` and `/health` to `grepbase-api:8000` with WebSocket upgrade headers), and add `grepbase-frontend` and `grepbase-nginx` to `docker-compose.yml` and `docker-compose.dev.yml`, verified by `docker compose up -d --build` and `http://localhost:3000` serving the Studio UI and proxying `/health` returning `{"status":"ok"}`.
