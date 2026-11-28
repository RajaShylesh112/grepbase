# platform-infra Specification

## Purpose

Provides the self-hosted container runtime, configuration management, health monitoring, and database schema migration foundation for GrepBase.

## Requirements

### Requirement: Self-hosted container stack
The system SHALL provide a Docker Compose configuration that starts PostgreSQL, Redis, MinIO, and the backend API service with persistent named volumes and service health checks.

#### Scenario: Stack starts and reports healthy
- **WHEN** an operator starts the Compose stack with valid environment variables
- **THEN** PostgreSQL, Redis, MinIO, and the API service start and pass their health checks

### Requirement: API health endpoint
The system SHALL expose a `GET /health` endpoint that verifies database and cache connectivity and returns HTTP 200 when operational.

#### Scenario: Health check succeeds
- **WHEN** a client requests `GET /health` while PostgreSQL and Redis are reachable
- **THEN** the API returns HTTP 200 with `{"status": "ok"}`

#### Scenario: Health check fails when database is unreachable
- **WHEN** a client requests `GET /health` while PostgreSQL is unavailable
- **THEN** the API returns HTTP 503 with a structured error response

### Requirement: Environment-driven configuration
The system SHALL load all runtime secrets, database URLs, and service endpoints from environment variables and fail fast on startup if required configuration is missing.

#### Scenario: Missing required environment variable
- **WHEN** the API starts without `DATABASE_URL` or `SECRET_KEY` configured
- **THEN** startup fails immediately with a clear configuration validation error

### Requirement: Reversible platform migrations
The system SHALL manage all `public` schema tables through reversible Alembic migrations.

#### Scenario: Initial migration applies cleanly
- **WHEN** `alembic upgrade head` runs against an empty PostgreSQL database
- **THEN** the platform tables are created in the `public` schema without errors
