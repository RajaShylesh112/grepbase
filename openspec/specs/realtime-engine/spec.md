# realtime-engine Specification

## Purpose

Streams live PostgreSQL table changes (`INSERT`, `UPDATE`, `DELETE`) and client broadcast messages over WebSockets using `LISTEN/NOTIFY`.

## Requirements

### Requirement: Table change-data-capture toggle
The system SHALL allow a project owner to enable or disable realtime change notifications on a tenant table (`POST /api/v1/projects/{id}/tables/{table}/realtime`), installing or removing a PostgreSQL `NOTIFY` trigger.

#### Scenario: Enable realtime on a table
- **WHEN** a project owner enables realtime on `todos`
- **THEN** PostgreSQL attaches an `AFTER INSERT OR UPDATE OR DELETE` trigger emitting `pg_notify` events to `grepbase_realtime`

### Requirement: WebSocket subscription and live streaming
The system SHALL expose a WebSocket endpoint at `/api/v1/projects/{id}/realtime` where authenticated clients can subscribe to table changes (`postgres_changes`) and receive live JSON events when rows are inserted, updated, or deleted.

#### Scenario: Client receives live INSERT event
- **WHEN** a client subscribes to table `todos` over WebSocket and a row is inserted into `todos`
- **THEN** the WebSocket client receives a JSON event with `event: "INSERT"`, `table: "todos"`, and the row payload

### Requirement: Broadcast messaging
The system SHALL support ephemeral client-to-client broadcast messages on a subscribed channel over the realtime WebSocket connection.

#### Scenario: Client broadcasts message to channel subscribers
- **WHEN** one subscribed WebSocket client sends a `broadcast` event on channel `"room-1"`
- **THEN** all other clients subscribed to `"room-1"` in the same project receive the broadcast payload
