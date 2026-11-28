# Tasks

## 1. Design Tokens & Routing Foundation

- [x] 1.1 Extend `frontend/tailwind.config.js`, `frontend/index.html`, and `frontend/src/index.css` with Supabase dark tokens (`#121212`, `#171717`, `#1f1f1f`, `#2e2e2e`, `#3ecf8e`), `Inter`/`JetBrains Mono` typography, and scrollbar styling; verify `pnpm build` compiles without CSS errors.
- [x] 1.2 Update `frontend/src/App.tsx` and `frontend/src/pages/LoginPage.tsx` to serve `/` as the public landing page, `/login` and `/signup` as dedicated auth routes (redirecting authenticated users to `/dashboard`), and `/dashboard/*` behind `<ProtectedRoute>` (with `/dashboard/jobs` aliased to `/dashboard/integrations`); verify route transitions in `frontend/src/test/app.test.tsx`.

## 2. Public Supabase-Mimic Landing Page

- [x] 2.1 Build `frontend/src/pages/LandingPage.tsx` matching live `supabase.com`: sticky blurred `64px` navbar (`Product`, `Developers`, `Solutions`, `Pricing`, `Docs`, GitHub badge, `Sign in`, `Start your project` / `Go to Dashboard`), 2-column asymmetric hero (`Build in a weekend` / `Scale to millions`), 7-card Product Bento Grid (Postgres Database, Authentication, Edge Functions, Storage, Realtime, Vector, Data APIs), interactive Dashboard Preview (`Table Editor`, `SQL Editor`, `RLS Policies` tabs), Framework Quickstarts (`React`, `Next.js`, `Flutter`, `Svelte`, `Vue`, `Nuxt`), Open Source / Self-Hosted section, bottom CTA, and multi-column footer (including `Cron`); verify rendering and tab switching via Vitest in `frontend/src/test/app.test.tsx`.

## 3. Supabase Studio Shell

- [x] 3.1 Build `frontend/src/components/StudioShell.tsx` (replacing `Layout.tsx`) with a collapsible `48px` icon rail, contextual `240px` secondary sidebar, `48px` top breadcrumb bar (project switcher, inline New Project modal, schema badge, `Connect` modal displaying API URL and `anon`/`service_role` keys, and user menu), and `Ctrl/Cmd+K` command palette; verify all Studio navigation links and `Connect` modal render in `frontend/src/test/app.test.tsx`.

## 4. Core Studio Workspaces (Table Editor, SQL Editor, Integrations)

- [x] 4.1 Build `frontend/src/pages/TableEditorPage.tsx` (`/dashboard/editor`) with a spreadsheet data grid (typed column headers, row selection, insert-row drawer, filter/refresh bar) and polish `DatabasePage.tsx` (`/dashboard/database`) for schema/RLS policy management; verify table grid rendering with mocked REST rows in `frontend/src/test/app.test.tsx`.
- [x] 4.2 Upgrade `frontend/src/pages/SqlEditorPage.tsx` (`/dashboard/sql`) to a split-pane workspace with saved snippets/schema sidebar, `Ctrl/Cmd+Enter` query execution, inline AI SQL/explain prompt bar, and tabbed Table/JSON results; verify query execution renders tabular results in `frontend/src/test/app.test.tsx`.
- [x] 4.3 Refactor `JobsPage.tsx` into `frontend/src/pages/IntegrationsPage.tsx` (`/dashboard/integrations`, aliased at `/dashboard/jobs`) presenting **Cron Jobs** (`/cron`) and **Queues / Background Jobs** (`/jobs`) in Supabase's Integrations layout; verify both tabs fetch and render data cleanly.

## 5. Remaining Studio Pages & End-to-End Verification

- [x] 5.1 Restyle `OverviewPage.tsx`, `AuthenticationPage.tsx`, `StoragePage.tsx`, `RealtimePage.tsx`, `FunctionsPage.tsx`, `LogsPage.tsx`, `AiAssistantPage.tsx`, and `SettingsPage.tsx` to use Supabase Studio surfaces, hairline borders, split-pane lists/drawers, and status badges without breaking any existing API calls; verify `pnpm test` and `pnpm build` pass cleanly.
- [x] 5.2 Rebuild the frontend container (`docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build grepbase-frontend` and `docker restart grepbase-nginx`) and verify `http://localhost:3000/` returns `200` and serves the new bundle.
