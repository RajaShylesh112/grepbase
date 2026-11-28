# background-jobs Specification

## Purpose

Provides persistent Redis-backed background job queues, retry handling, scheduled cron jobs, and worker execution for GrepBase projects.

## Requirements

### Requirement: Enqueue and inspect background jobs
The system SHALL allow authorized project callers to enqueue background jobs (`POST /api/v1/projects/{id}/jobs`) and inspect job status and history (`GET /api/v1/projects/{id}/jobs`, `GET /api/v1/projects/{id}/jobs/{job_id}`).

#### Scenario: Enqueue a background job
- **WHEN** a project owner submits `POST /api/v1/projects/{id}/jobs` with a job type and JSON payload
- **THEN** the system persists the job record as `pending`, pushes its ID to Redis, and returns HTTP 201

### Requirement: Worker execution and retries
The system SHALL execute queued jobs in a background worker process, updating status to `completed` on success or retrying up to `max_attempts` before marking `failed`.

#### Scenario: Job fails and retries
- **WHEN** a job handler raises an error while `attempts < max_attempts`
- **THEN** the worker increments `attempts`, records `last_error`, and re-queues the job

### Requirement: Scheduled cron jobs
The system SHALL allow project owners to create (`POST /api/v1/projects/{id}/cron`), list (`GET /api/v1/projects/{id}/cron`), and delete (`DELETE /api/v1/projects/{id}/cron/{cron_id}`) recurring cron schedules.

#### Scenario: Create a recurring cron schedule
- **WHEN** a project owner submits a valid 5-field cron expression and target job type
- **THEN** the system persists the cron schedule and returns HTTP 201
