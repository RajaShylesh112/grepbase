# auto-rest-api Specification

## Purpose

Dynamically exposes tables inside a project's isolated PostgreSQL schema as RESTful CRUD endpoints using database catalog introspection.

## Requirements

### Requirement: Schema table discovery
The system SHALL inspect `information_schema` for a project's schema (`project_<id>`) and return available tables and column metadata at `GET /api/v1/projects/{id}/tables`.

#### Scenario: Listing tables in a project
- **WHEN** an authenticated project owner requests `GET /api/v1/projects/{id}/tables`
- **THEN** the system returns HTTP 200 with each table's name and column definitions (name, data type, nullability)

### Requirement: Dynamic row listing and insertion
The system SHALL support listing rows (`GET /api/v1/projects/{id}/rest/{table}`) and inserting rows (`POST /api/v1/projects/{id}/rest/{table}`) for any table existing in `project_<id>`, authenticating callers via either project owner JWT or a valid `apikey` header (`anon` or `service_role`) with optional user JWT.

#### Scenario: Insert and read rows from a dynamically created table
- **WHEN** a client inserts a valid JSON object into `POST /api/v1/projects/{id}/rest/todos` and then requests `GET /api/v1/projects/{id}/rest/todos`
- **THEN** the insert returns HTTP 201 with the created row and the subsequent GET returns HTTP 200 containing that row

#### Scenario: Client authenticates using project anon apikey
- **WHEN** a client sends `GET /api/v1/projects/{id}/rest/todos` with a valid `apikey` header for that project
- **THEN** the system executes the query under that project's RLS context and returns HTTP 200

#### Scenario: Unknown table requested
- **WHEN** a client requests `/api/v1/projects/{id}/rest/nonexistent`
- **THEN** the system returns HTTP 404 with error code `TABLE_NOT_FOUND`

### Requirement: Dynamic row update and deletion
The system SHALL support updating (`PATCH /api/v1/projects/{id}/rest/{table}/{row_id}`) and deleting (`DELETE /api/v1/projects/{id}/rest/{table}/{row_id}`) rows by primary key using parameterized queries.

#### Scenario: Update existing row
- **WHEN** a client sends a partial JSON payload to `PATCH /api/v1/projects/{id}/rest/todos/{row_id}`
- **THEN** only the specified columns are updated and the system returns HTTP 200 with the updated row

#### Scenario: Delete non-existent row
- **WHEN** a client calls `DELETE /api/v1/projects/{id}/rest/todos/{row_id}` for an ID that does not exist
- **THEN** the system returns HTTP 404 with error code `ROW_NOT_FOUND`

### Requirement: Identifier validation against SQL injection
The system SHALL validate all table and column identifiers against `information_schema` before constructing any dynamic SQL statement and bind all values as query parameters.

#### Scenario: Malicious table name rejected
- **WHEN** a client passes SQL injection characters in `{table}` (such as `todos; DROP TABLE users;--`)
- **THEN** the system rejects the request with HTTP 400 or 404 without executing unvalidated SQL

### Requirement: PostgREST-style filtering, sorting, and projection
The system SHALL support query parameters on `GET /api/v1/projects/{id}/rest/{table}` for filtering (`<col>=eq.<val>`, `neq`, `gt`, `lt`, `gte`, `lte`, `ilike`), sorting (`order=<col>.asc|desc`), and column projection (`select=col1,col2`), validating all column names against `information_schema`.

#### Scenario: Filtered, sorted, and projected query
- **WHEN** a client requests `GET /api/v1/projects/{id}/rest/todos?done=eq.false&order=id.desc&select=id,title`
- **THEN** the system returns only matching rows ordered by `id` descending with only `id` and `title` fields

#### Scenario: Unsupported filter operator rejected
- **WHEN** a client sends an unknown operator such as `?title=hack.1`
- **THEN** the system returns HTTP 400 with error code `INVALID_FILTER`

### Requirement: Remote procedure calls (RPC)
The system SHALL allow authorized callers to invoke PostgreSQL functions in `project_<id>` via `POST /api/v1/projects/{id}/rpc/{fn}` with JSON arguments.

#### Scenario: Invoke a SQL function via RPC
- **WHEN** a caller sends `POST /api/v1/projects/{id}/rpc/add_numbers` with `{"a": 2, "b": 3}`
- **THEN** the system verifies the function exists in `project_<id>` and returns HTTP 200 with the function result
