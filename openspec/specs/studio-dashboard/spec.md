# studio-dashboard Specification

## Purpose

Provides the self-hosted React web dashboard for managing GrepBase projects, databases, SQL, authentication, storage, realtime, functions, jobs, logs, AI assistant, and settings.

## Requirements

### Requirement: Dashboard authentication and project selection
The system SHALL gate `/dashboard/*` behind JWT authentication (redirecting unauthenticated requests to `/login`), persist the user's JWT session, and provide a top-bar project switcher and project creation flow across all Studio pages.

#### Scenario: Unauthenticated user visits a dashboard route
- **WHEN** an unauthenticated user navigates to `/dashboard` or any `/dashboard/*` sub-route
- **THEN** the system redirects them to `/login`

#### Scenario: User logs in and selects a project
- **WHEN** an authenticated user selects or creates a project in the Studio top-bar project switcher
- **THEN** the dashboard updates the active project context across all Studio pages

### Requirement: Eleven-page Supabase-inspired Studio navigation
The system SHALL expose a Supabase-mimic Studio shell under `/dashboard/*` with a collapsible icon rail, contextual secondary sidebar, top breadcrumb bar, `Connect` modal, and `Ctrl/Cmd+K` command palette covering Overview, Table Editor, SQL Editor, Database & RLS, Authentication, Storage, Realtime, Edge Functions, Integrations (Cron & Queues), Logs, AI Assistant, and Settings.

#### Scenario: Navigating between Studio pages
- **WHEN** an authenticated user with an active project selects any Studio section from the icon rail, secondary sidebar, or command palette
- **THEN** the dashboard renders that section's workspace and live data via the GrepBase API

#### Scenario: Exposing Background Jobs & Cron under Integrations
- **WHEN** a user opens Integrations (`/dashboard/integrations` or `/dashboard/jobs`)
- **THEN** the dashboard renders both Scheduled Cron Jobs (`/cron`) and Background Job Queues (`/jobs`) in a Supabase Integrations-style layout

### Requirement: Typed API client and error feedback
The system SHALL route all HTTP requests through a centralized typed fetch wrapper that attaches the Bearer token and surfaces structured API error messages to the user.

#### Scenario: API error surfaced in UI
- **WHEN** a backend endpoint returns an error envelope (`{"error": {"code", "message"}}`)
- **THEN** the dashboard displays the human-readable error message without crashing

### Requirement: Interactive Table Editor and SQL Editor workspaces
The system SHALL render Table Editor (`/dashboard/editor`) as a structured spreadsheet grid with typed column headers, row insertion/inspection drawer, and filter/refresh controls, and SHALL render SQL Editor (`/dashboard/sql`) as a split-pane workspace with schema/snippet sidebar, `Ctrl/Cmd+Enter` execution, AI query/explain prompt bar, and tabular/JSON result tabs.

#### Scenario: Inspecting table rows in Table Editor
- **WHEN** a user selects a table in Table Editor
- **THEN** the dashboard displays rows in a formatted data grid with column names and types instead of raw JSON text

#### Scenario: Executing SQL with keyboard shortcut
- **WHEN** a user presses `Ctrl+Enter` or `Cmd+Enter` in the SQL Editor
- **THEN** the dashboard executes the query against the active project and renders the result rows in a structured table view
