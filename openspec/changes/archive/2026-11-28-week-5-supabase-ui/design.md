# Design

## Context

See `proposal.md` for motivation and scope. Currently `frontend/src/App.tsx` gates `/` with `LoginPage`, `Layout.tsx` renders a single flat `w-64` sidebar, and `DatabasePage.tsx` / `SqlEditorPage.tsx` render raw `<pre>` JSON dumps. All backend `/api/v1/*` endpoints and Nginx SPA routing are already operational.

## Goals / Non-Goals

**Goals:**
- Deliver a high-fidelity Supabase-mimic dark UI (`#121212` / `#171717` / `#1f1f1f` surfaces, `#2e2e2e` hairline borders, `#3ecf8e` brand emerald, crisp monospace/tabular typography).
- Separate public marketing (`/`) and auth (`/login`, `/signup`) from the authenticated Studio workspace (`/dashboard/*`).
- Upgrade the Studio shell (icon rail + contextual secondary sidebar + top breadcrumb bar + `Connect` modal + `Ctrl/Cmd+K` command palette) and core workspaces (Table Editor, SQL Editor, Integrations Cron & Queues).

**Non-Goals:**
- No backend API, database migration, or Nginx config changes.
- No third-party heavy editor bundles (e.g., Monaco) unless lightweight; keep bundle fast with clean, accessible React + Tailwind + `lucide-react` components.
- No fake telemetry or hardcoded non-functional buttons—every action wires to real GrepBase APIs or clearly states its scope.

## Decisions

1. **Routing Architecture (`/`, `/login`, `/signup`, `/dashboard/*`)**
   - *Choice*: Keep `/` accessible to everyone as the public landing page (with a "Go to Dashboard" CTA when logged in), move `LoginPage` to `/login` and `/signup`, and nest all Studio pages under `/dashboard/*` with `<ProtectedRoute>` redirecting unauthenticated users to `/login`. Keep `/jobs` aliased to `/dashboard/integrations` so existing bookmarks work.
   - *Alternative*: Keep `/` as Studio when logged in and landing page when logged out. Rejected because users should be able to view the landing page or bookmark `/dashboard/*` predictably, matching `supabase.com` vs `supabase.com/dashboard`.

2. **Jobs Placement: Integrations (Cron & Queues)**
   - *Choice*: On the official Supabase platform, scheduled tasks (`pg_cron`) and durable queues (`pgmq`) are exposed to developers under **Integrations → Cron** and **Integrations → Queues** (as well as linked from Database). GrepBase's `/jobs` and `/cron` endpoints map cleanly to a unified **Integrations (`/dashboard/integrations`)** page with **Cron Jobs** and **Queues / Jobs** tabs, while keeping `/dashboard/jobs` as a route alias.
   - *Alternative*: Hide jobs completely or leave as a generic "Jobs" link. Rejected because developers need visibility into cron schedules and queued jobs, and Integrations matches Supabase Studio's mental model.

3. **Supabase Design Tokens in Tailwind (Verified against live `supabase.com`)**
   - *Choice*: Extend `frontend/tailwind.config.js` with semantic `sb-*` color tokens (`bg: #121212`, `surface: #171717`, `surface-2: #1f1f1f`, `border: #2e2e2e`, `brand: #3ecf8e`, `brand-solid: #006239`, `brand-muted: #24b47e`, `text: #f2f2f2`, `muted: #898989`) and `Inter` (`font-weight: 450` body) / `JetBrains Mono` font stacks in `index.html` / `index.css`. Primary solid CTAs use `#006239` (`oklch(0.43627 0.11 157.5)`) with `#f2f2f2` text and a `1px` inner bevel (`inset 0 0 0 1px rgba(255,255,255,0.1)`), while `#3ecf8e` is used for accent text, active indicators, and badges.
   - *Alternative*: Ad-hoc `zinc-*` classes. Rejected because inconsistent `zinc-900/60` and `rounded-xl` cards caused the current generic look.

4. **Studio Shell Composition**
   - *Choice*: Split `Layout.tsx` into `StudioShell.tsx` composed of:
     - `IconRail` (`48px` wide, collapsible tooltipped icons for Overview, Table Editor, SQL Editor, Database, Auth, Storage, Realtime, Edge Functions, Integrations, Logs, AI Assistant, Settings).
     - `SecondarySidebar` (`240px` wide, collapsible, context-aware: e.g., lists tables on Table Editor, saved snippets + schema on SQL Editor, sub-navigation on Database/Auth/Integrations/Settings).
     - `TopBar` (`48px` high: GrepBase logo, Org/Project breadcrumb selector + quick New Project modal, schema pill, `Connect` modal button showing Project URL & `anon`/`service_role` keys, `⌘K` Command Palette trigger, and user menu).

## Risks / Trade-offs

- **Existing Frontend Tests (`app.test.tsx`)**: Existing tests assert `"GrepBase Studio"` on `/` when unauthenticated and 11 sidebar links at `/`. → *Mitigation*: Update `app.test.tsx` in the same change to cover `/`, `/login`, `/dashboard/*` redirect, and all Studio navigation items.
- **Responsive Mobile Layout**: Dual sidebars (`48px + 240px`) can crowd narrow viewports. → *Mitigation*: Auto-collapse `SecondarySidebar` below `md` breakpoint with a toggle button in `TopBar`.
