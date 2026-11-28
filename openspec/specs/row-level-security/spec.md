# row-level-security Specification

## Purpose

Enforces PostgreSQL Row-Level Security (RLS) policies on tenant tables using per-transaction user and role claims.

## Requirements

### Requirement: RLS toggle and policy management
The system SHALL allow a project owner to enable or disable RLS on a tenant table (`POST /api/v1/projects/{id}/tables/{table}/rls`) and create, list, or drop PostgreSQL RLS policies (`GET/POST/DELETE /api/v1/projects/{id}/tables/{table}/policies`).

#### Scenario: Owner creates a per-user RLS policy
- **WHEN** the project owner creates a `SELECT` policy using `current_setting('app.current_user_id', true)` on `todos`
- **THEN** PostgreSQL enables RLS on `project_<id>.todos` and stores the policy in `pg_policies`

### Requirement: Per-transaction claim injection
The system SHALL inject `app.current_user_id` and `app.current_role` via `SET LOCAL` inside every tenant database transaction, switching to a non-superuser tenant role for `anon`/user requests while allowing `service_role` to bypass RLS.

#### Scenario: Anon request sees only permitted rows
- **WHEN** a user queries `/api/v1/projects/{id}/rest/todos` with an `anon` key and user JWT
- **THEN** PostgreSQL evaluates the table's RLS policies against `app.current_user_id` and returns only matching rows

#### Scenario: Service role bypasses RLS
- **WHEN** a request authenticates with a `service_role` key
- **THEN** PostgreSQL executes the query without RLS row filtering
