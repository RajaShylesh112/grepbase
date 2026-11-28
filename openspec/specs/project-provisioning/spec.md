# project-provisioning Specification

## Purpose

Provides multi-tenant project management with isolated PostgreSQL schemas per project and a SQL execution interface for managing tenant tables.

## Requirements

### Requirement: Project creation and schema provisioning
The system SHALL allow an authenticated user to create a project via `POST /api/v1/projects`, automatically provisioning an isolated PostgreSQL schema named `project_<id>`.

#### Scenario: Successful project provisioning
- **WHEN** an authenticated user submits `POST /api/v1/projects` with a valid project name
- **THEN** the system records the project in `public.projects`, creates the PostgreSQL schema `project_<id>`, and returns HTTP 201 with the project metadata

### Requirement: Project listing and ownership enforcement
The system SHALL list only projects owned by the authenticated user on `GET /api/v1/projects` and deny access to projects owned by other users.

#### Scenario: User lists own projects
- **WHEN** an authenticated user calls `GET /api/v1/projects`
- **THEN** the system returns HTTP 200 containing only projects whose `owner_id` matches the user

#### Scenario: User accesses another user's project
- **WHEN** an authenticated user requests `GET /api/v1/projects/{id}` for a project they do not own
- **THEN** the system returns HTTP 403 with error code `FORBIDDEN`

### Requirement: Project deletion and schema cleanup
The system SHALL allow a project owner to delete a project via `DELETE /api/v1/projects/{id}` and drop its dedicated PostgreSQL schema.

#### Scenario: Owner deletes project
- **WHEN** the project owner calls `DELETE /api/v1/projects/{id}`
- **THEN** the system drops the `project_<id>` schema with cascade, removes the project record, and returns HTTP 204

### Requirement: Tenant-scoped SQL execution
The system SHALL allow a project owner to execute SQL statements scoped to their project schema via `POST /api/v1/projects/{id}/sql` and return query results or affected row counts.

#### Scenario: Creating a table via SQL endpoint
- **WHEN** the project owner submits a valid `CREATE TABLE` statement to `POST /api/v1/projects/{id}/sql`
- **THEN** the table is created inside `project_<id>` (not `public`) and the endpoint returns HTTP 200 with execution metadata

#### Scenario: Invalid SQL syntax
- **WHEN** the project owner submits malformed SQL to `POST /api/v1/projects/{id}/sql`
- **THEN** the system returns HTTP 400 with error code `SQL_EXECUTION_ERROR` and the database error message
