# platform-logs Specification

## Purpose

Records and exposes project activity and execution logs across SQL queries, serverless functions, and background jobs.

## Requirements

### Requirement: Unified project activity logs
The system SHALL record execution events (category, status, message, metadata, timestamp) in `public.activity_logs` and allow project owners to query them with optional category filtering at `GET /api/v1/projects/{id}/logs`.

#### Scenario: Query logs filtered by category
- **WHEN** a project owner requests `GET /api/v1/projects/{id}/logs?category=function`
- **THEN** the system returns recent function execution logs for that project ordered newest-first
