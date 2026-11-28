# Proposal

## Why

GrepBase's Week 4 frontend (`frontend/src/`) implements functional API wiring across 11 routes, but currently drops unauthenticated visitors directly onto a bare login card at `/` and renders Studio pages with generic zinc cards and raw `<pre>` JSON dumps (`DatabasePage`, `SqlEditorPage`). To deliver an authentic, developer-grade Supabase experience, GrepBase needs both a Supabase-style public landing page at `/` and a high-fidelity Supabase Studio workspace at `/dashboard/*`—including proper placement of Background Jobs & Cron under **Integrations (Cron & Queues)**, matching how official Supabase Studio exposes `pg_cron` and `pgmq` to developers.

## What Changes

- **Public Marketing Landing Page (`/`) & Auth Routes (`/login`, `/signup`)**:
  - Replace the root unauthenticated login gate with a Supabase-inspired landing page featuring a sticky top navbar, hero section with CTAs (`Start your project`, `Sign in`), interactive product tabs/bento grid (Postgres Database, Authentication, Edge Functions, Storage, Realtime, AI & Vectors, Cron & Queues), self-hosted architecture highlights, and footer.
  - Move authentication forms to `/login` and `/signup` with Supabase-styled split/centered auth cards and automatic redirect to `/dashboard` when authenticated.
- **Supabase Studio Shell & Design System (`/dashboard/*`)**:
  - Adopt Supabase Studio's exact dark visual tokens (`#121212` canvas, `#171717` / `#1f1f1f` surfaces, `#2e2e2e` hairline borders, `#3ecf8e` brand emerald, crisp monospace badges and tabular data).
  - Replace the single flat sidebar in `Layout.tsx` with Supabase Studio's **collapsible icon rail (`48px`) + contextual secondary sub-sidebar (`240px`) + top breadcrumb header** (project switcher, `Connect` modal with API URL & `anon`/`service_role` keys, `Ctrl+K` / `⌘K` command palette, and user menu).
- **Rich Studio Workspaces (Replacing Raw `<pre>` Dumps)**:
  - **Table Editor (`/dashboard/editor`) & Database (`/dashboard/database`)**: Spreadsheet-style data grid with typed column headers, row insertion/inspection drawer, and visual RLS policy manager.
  - **SQL Editor (`/dashboard/sql`)**: Split-pane workspace with schema/snippet sidebar, keyboard-shortcut execution (`Ctrl/Cmd+Enter`), inline AI SQL/optimize prompt bar, and tabbed table/JSON results.
  - **Integrations — Cron & Queues (`/dashboard/integrations`, with `/dashboard/jobs` alias)**: Expose GrepBase's existing `/jobs` and `/cron` APIs in Supabase's Integrations layout (Cron Jobs + Queues) rather than a generic top-level "Jobs" item.
  - **Polished Auth, Storage, Realtime, Functions, Logs, AI Assistant, and Settings** views aligned with Supabase Studio's split-pane tables, drawers, and status pills.
- **No Backend Breaking Changes**: All existing FastAPI `/api/v1/*` endpoints remain unchanged.

## Capabilities

### New Capabilities
- `public-landing-page`: Public Supabase-inspired marketing landing page at `/` with product showcase, navigation, and dedicated `/login` and `/signup` entry routes.

### Modified Capabilities
- `studio-dashboard`: Move Studio to `/dashboard/*`, introduce the Supabase Studio shell (icon rail, secondary sidebar, top bar, Connect modal, command palette), upgrade Table Editor, SQL Editor, and all product views to Supabase's visual/interactive patterns, and surface Jobs & Cron under Integrations (Cron & Queues).

## Impact

- **Frontend (`frontend/src/`, `frontend/tailwind.config.js`, `frontend/index.html`)**: New landing page, auth pages, Studio shell components, design tokens, refactored pages, and updated `frontend/src/test/app.test.tsx` unit tests.
- **Specs (`openspec/specs/studio-dashboard/spec.md`, new `openspec/specs/public-landing-page/spec.md`)**: Updated navigation, routing, and UI requirements.
- **Backend / Infra**: No changes required to FastAPI, Postgres, Redis, RustFS, or Nginx (Nginx already serves SPA fallback to `index.html`).
