# reverse-proxy-gateway Specification

## Purpose

Provides an Nginx reverse proxy gateway routing dashboard UI, REST API, and WebSocket traffic through a single self-hosted entry point.

## Requirements

### Requirement: Unified HTTP and WebSocket routing
The system SHALL configure Nginx to serve the React Studio at `/` and proxy `/api/` and `/health` requests (including WebSocket `Upgrade` headers for `/api/v1/projects/*/realtime`) to the FastAPI backend.

#### Scenario: Single-origin API and dashboard routing
- **WHEN** a user opens the Nginx entry URL (`http://localhost:3000` or `:80`)
- **THEN** the Studio UI loads at `/` and `/api/v1/*` + WebSocket connections proxy seamlessly to `grepbase-api:8000`
