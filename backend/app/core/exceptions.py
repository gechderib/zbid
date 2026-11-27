"""Consistent error schema and domain exceptions.

docs/security.md §2: error responses never leak stack traces, SQL text, or internal paths
outside local dev. Every domain exception maps to one HTTP status via the handler registered
in main.py.
"""

from __future__ import annotations


class AppError(Exception):
    """Base class for all domain errors that should become a clean HTTP response."""

    status_code: int = 400
    error_code: str = "APP_ERROR"

    def __init__(self, message: str, *, error_code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if error_code:
            self.error_code = error_code


class NotFoundError(AppError):
    status_code = 404
    error_code = "NOT_FOUND"


class ConflictError(AppError):
    status_code = 409
    error_code = "CONFLICT"


class ForbiddenError(AppError):
    status_code = 403
    error_code = "FORBIDDEN"


class UnauthorizedError(AppError):
    status_code = 401
    error_code = "UNAUTHORIZED"


class ValidationAppError(AppError):
    status_code = 422
    error_code = "VALIDATION_ERROR"


class RateLimitedError(AppError):
    status_code = 429
    error_code = "RATE_LIMITED"


class InvalidStateTransitionError(ConflictError):
    error_code = "INVALID_STATE_TRANSITION"
