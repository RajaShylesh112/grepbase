from __future__ import annotations

from typing import Any


class GrepBaseError(Exception):
    """Base application error rendered as structured JSON."""

    code: str = "INTERNAL_ERROR"
    status_code: int = 500

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        status_code: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.details: dict[str, Any] = details or {}


class BadRequestError(GrepBaseError):
    code = "BAD_REQUEST"
    status_code = 400


class AuthenticationError(GrepBaseError):
    code = "UNAUTHENTICATED"
    status_code = 401


class ForbiddenError(GrepBaseError):
    code = "FORBIDDEN"
    status_code = 403


class NotFoundError(GrepBaseError):
    code = "RESOURCE_NOT_FOUND"
    status_code = 404


class ConflictError(GrepBaseError):
    code = "CONFLICT"
    status_code = 409


class ServiceUnavailableError(GrepBaseError):
    code = "SERVICE_UNAVAILABLE"
    status_code = 503
