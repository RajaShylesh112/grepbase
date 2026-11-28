# api-keys Specification

## Purpose

Manages project-scoped `anon` and `service_role` API keys for client application authentication, key rotation, and revocation.

## Requirements

### Requirement: Automatic project key provisioning
The system SHALL automatically generate an `anon` key and a `service_role` key whenever a new project is created, storing only cryptographic hashes at rest in `public.api_keys`.

#### Scenario: Keys returned once at project creation or rotation
- **WHEN** an owner creates a project or rotates a project API key
- **THEN** the plaintext key is returned once in the response and only its SHA-256 hash and key prefix are persisted

### Requirement: API key listing and rotation
The system SHALL allow a project owner to list active key metadata (`GET /api/v1/projects/{id}/keys`), rotate a key (`POST /api/v1/projects/{id}/keys/{key_id}/rotate`), and revoke a key (`DELETE /api/v1/projects/{id}/keys/{key_id}`).

#### Scenario: Owner rotates anon key
- **WHEN** the project owner calls `POST /api/v1/projects/{id}/keys/{key_id}/rotate`
- **THEN** the previous key hash is invalidated and a new plaintext key is returned with HTTP 200

### Requirement: API key header authentication
The system SHALL authenticate tenant data requests carrying an `apikey` header by verifying its hash against `public.api_keys` and resolving the associated project and role (`anon` or `service_role`).

#### Scenario: Invalid or revoked API key rejected
- **WHEN** a client sends an unknown or revoked `apikey` header
- **THEN** the system returns HTTP 401 with error code `INVALID_API_KEY`
