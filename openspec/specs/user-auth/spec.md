# user-auth Specification

## Purpose

Manages platform user registration, Argon2 password security, and JWT access and refresh token authentication for GrepBase.

## Requirements

### Requirement: User registration
The system SHALL allow new platform users to register via `POST /api/v1/auth/signup` with a valid email and a password of at least 8 characters, storing passwords as Argon2 hashes.

#### Scenario: Successful signup
- **WHEN** a client submits `POST /api/v1/auth/signup` with a unique valid email and password
- **THEN** the system creates the user, hashes the password with Argon2, and returns HTTP 201 with the user profile excluding the password hash

#### Scenario: Duplicate email rejected
- **WHEN** a client submits `POST /api/v1/auth/signup` with an email that already exists
- **THEN** the system returns HTTP 409 with error code `EMAIL_ALREADY_EXISTS`

### Requirement: User login and token issuance
The system SHALL authenticate existing users via `POST /api/v1/auth/login` and return a short-lived JWT access token and a refresh token.

#### Scenario: Valid credentials
- **WHEN** a user submits `POST /api/v1/auth/login` with matching email and password
- **THEN** the system returns HTTP 200 containing `access_token`, `refresh_token`, and `token_type` set to `"bearer"`

#### Scenario: Invalid credentials
- **WHEN** a user submits `POST /api/v1/auth/login` with an unknown email or wrong password
- **THEN** the system returns HTTP 401 with error code `UNAUTHENTICATED`

### Requirement: Access token refresh
The system SHALL allow clients to exchange a valid refresh token at `POST /api/v1/auth/refresh` for a new access token.

#### Scenario: Valid refresh token
- **WHEN** a client sends a valid, unexpired refresh token to `POST /api/v1/auth/refresh`
- **THEN** the system returns HTTP 200 with a newly signed access token

#### Scenario: Expired or invalid refresh token
- **WHEN** a client sends a malformed or expired refresh token to `POST /api/v1/auth/refresh`
- **THEN** the system returns HTTP 401 with error code `INVALID_TOKEN`

### Requirement: Authenticated user profile
The system SHALL return the authenticated user's profile at `GET /api/v1/auth/me` when presented with a valid Bearer access token.

#### Scenario: Authenticated request
- **WHEN** a client calls `GET /api/v1/auth/me` with a valid `Authorization: Bearer <token>` header
- **THEN** the system returns HTTP 200 with the current user's `id`, `email`, and `created_at`
