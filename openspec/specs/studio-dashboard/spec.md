# studio-dashboard Specification

## Purpose

Provides the self-hosted React web dashboard for managing GrepBase projects, databases, SQL, authentication, storage, realtime, functions, jobs, logs, AI assistant, and settings.

## Requirements

### Requirement: Dashboard authentication and project selection
The system SHALL provide a login/signup flow that persists the user's JWT session and allows creating and selecting an active project across all dashboard pages.

#### Scenario: User logs in and selects a project
- **WHEN** a user signs in via the dashboard login form
- **THEN** the dashboard loads their projects and unlocks all project-scoped pages

### Requirement: Eleven-page Supabase-inspired Studio navigation
The system SHALL expose dedicated pages for Overview, Database, SQL Editor, Authentication, Storage, Realtime, Functions, Jobs, Logs, AI Assistant, and Settings.

#### Scenario: Navigating between Studio pages
- **WHEN** an authenticated user with an active project selects any of the 11 sidebar pages
- **THEN** the dashboard renders that page's live data and interactive actions via the GrepBase API

### Requirement: Typed API client and error feedback
The system SHALL route all HTTP requests through a centralized typed fetch wrapper that attaches the Bearer token and surfaces structured API error messages to the user.

#### Scenario: API error surfaced in UI
- **WHEN** a backend endpoint returns an error envelope (`{"error": {"code", "message"}}`)
- **THEN** the dashboard displays the human-readable error message without crashing
