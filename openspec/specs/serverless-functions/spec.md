# serverless-functions Specification

## Purpose

Enables deploying, configuring secrets for, and invoking custom HTTP-triggered Python backend functions per project.

## Requirements

### Requirement: Function deployment and management
The system SHALL allow project owners to deploy (`POST /api/v1/projects/{id}/functions`), list (`GET /api/v1/projects/{id}/functions`), and delete (`DELETE /api/v1/projects/{id}/functions/{name}`) Python functions.

#### Scenario: Deploy a Python function
- **WHEN** a project owner submits a function name and Python source defining `handler(event, env)`
- **THEN** the system validates Python syntax, stores the function, and returns HTTP 201

### Requirement: HTTP function invocation with secrets
The system SHALL allow authorized callers (`apikey` or owner JWT) to invoke deployed functions via `POST /api/v1/projects/{id}/functions/{name}/invoke` with a JSON payload, injecting project function secrets as `env` and enforcing an execution timeout.

#### Scenario: Invoke deployed function
- **WHEN** a caller invokes a deployed function with `{"name": "GrepBase"}`
- **THEN** the system executes the function in an isolated subprocess with project secrets and returns HTTP 200 with the function's JSON output

#### Scenario: Function exceeds timeout
- **WHEN** a function runs longer than the configured execution timeout
- **THEN** the system terminates the process and returns HTTP 504 with error code `FUNCTION_TIMEOUT`

### Requirement: Function secrets management
The system SHALL allow project owners to set (`PUT /api/v1/projects/{id}/functions/secrets`) and list secret key names (`GET /api/v1/projects/{id}/functions/secrets`) without exposing secret values after write.

#### Scenario: List secrets hides values
- **WHEN** a project owner lists function secrets
- **THEN** only secret keys and timestamps are returned, never plaintext secret values
