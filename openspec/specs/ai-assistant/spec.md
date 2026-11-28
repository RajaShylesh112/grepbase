# ai-assistant Specification

## Purpose

Provides pluggable Gemini and Ollama AI assistance for natural-language-to-validated-schema generation, AI RLS policy drafting, and SQL query optimization.

## Requirements

### Requirement: Pluggable AI provider with graceful fallback
The system SHALL abstract AI generation behind a common provider interface supporting Gemini and Ollama, returning a structured `503 AI_PROVIDER_UNAVAILABLE` error when no provider is configured or reachable.

#### Scenario: Provider unavailable
- **WHEN** an AI endpoint is called without a configured or reachable provider
- **THEN** the system returns HTTP 503 with error code `AI_PROVIDER_UNAVAILABLE` without crashing

### Requirement: Natural language to validated database schema
The system SHALL generate PostgreSQL `CREATE TABLE` DDL from a natural language prompt at `POST /api/v1/projects/{id}/ai/schema`, validate the generated SQL before execution, and optionally apply it to `project_<id>`.

#### Scenario: Generate and validate schema from prompt
- **WHEN** a project owner sends `"a blog with posts and comments"` to `POST /api/v1/projects/{id}/ai/schema`
- **THEN** the system returns validated DDL statements and never executes unvalidated or destructive (`DROP DATABASE`) SQL

### Requirement: AI-generated RLS policies and query optimization
The system SHALL generate PostgreSQL RLS policy definitions from natural language (`POST /api/v1/projects/{id}/ai/rls`) and analyze `SELECT` queries using PostgreSQL `EXPLAIN (FORMAT JSON)` (`POST /api/v1/projects/{id}/ai/optimize`).

#### Scenario: Optimize a slow SELECT query
- **WHEN** a project owner submits a `SELECT` query to `POST /api/v1/projects/{id}/ai/optimize`
- **THEN** the system runs `EXPLAIN (FORMAT JSON)` inside `project_<id>` and returns the query plan alongside AI index/query recommendations
