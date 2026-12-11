"""Exceptions raised by the solver.uno client.

API errors are classified by HTTP status, so a new error code introduced by the
API still lands in the right class; the code itself is always kept as a string.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .models import FieldError, Task

__all__ = [
    "SolverUnoError",
    "ConfigurationError",
    "ApiError",
    "ValidationError",
    "AuthenticationError",
    "InsufficientFundsError",
    "PermissionDeniedError",
    "NotFoundError",
    "RateLimitError",
    "ServerError",
    "TaskFailedError",
    "NetworkError",
]


class SolverUnoError(Exception):
    """Base class of every error raised by this package."""


class ConfigurationError(SolverUnoError):
    """Invalid configuration or argument; raised before any request is sent."""


class ApiError(SolverUnoError):
    """The API answered with a non-2xx status."""

    def __init__(
        self,
        status: int,
        code: str | None,
        message: str,
        *,
        request_id: str | None = None,
        docs: str | None = None,
        fields: list[FieldError] | None = None,
        retry_after: int | None = None,
        body: Any = None,
        idempotency_key: str | None = None,
    ) -> None:
        self.status = status
        self.code = code
        self.message = message
        self.request_id = request_id
        self.docs = docs
        self.fields: list[FieldError] = list(fields or [])
        self.retry_after = retry_after
        self.body = body
        self.idempotency_key = idempotency_key
        text = str(status)
        if code:
            text += f" {code}"
        if message:
            text += f": {message}"
        if request_id:
            text += f" (request {request_id})"
        super().__init__(text)


class ValidationError(ApiError):
    """400: a parameter is missing or invalid; ``fields`` says which."""


class AuthenticationError(ApiError):
    """401: the key is invalid, revoked or expired."""


class InsufficientFundsError(ApiError):
    """402: the balance or the key budget cannot cover the task."""


class PermissionDeniedError(ApiError):
    """403: IP not allowed, scope missing or captcha type disabled."""


class NotFoundError(ApiError):
    """404: the task does not exist (or belongs to another account)."""


class RateLimitError(ApiError):
    """429: rate limited, or the daily limit of the key was reached."""


class ServerError(ApiError):
    """5xx: a temporary problem on the server side or a proxy in front of it."""


class TaskFailedError(SolverUnoError):
    """``solve`` finished with a failed task (nothing is charged)."""

    def __init__(self, task: Task, idempotency_key: str | None = None) -> None:
        self.task = task
        self.code = task.error.code if task.error else None
        self.message = task.error.message if task.error else "task failed"
        self.idempotency_key = idempotency_key
        super().__init__(f"task {task.id} failed: {self.code or 'UNKNOWN'}: {self.message}")


class NetworkError(SolverUnoError):
    """DNS, connect, TLS, connection reset or timeout; the cause is chained."""

    def __init__(
        self,
        message: str,
        *,
        timeout: bool = False,
        cause: BaseException | None = None,
        idempotency_key: str | None = None,
    ) -> None:
        self.timeout = timeout
        self.cause = cause
        self.idempotency_key = idempotency_key
        super().__init__(message)


STATUS_CLASSES: dict[int, type[ApiError]] = {
    400: ValidationError,
    401: AuthenticationError,
    402: InsufficientFundsError,
    403: PermissionDeniedError,
    404: NotFoundError,
    429: RateLimitError,
}


def error_class(status: int) -> type[ApiError]:
    if status >= 500:
        return ServerError
    return STATUS_CLASSES.get(status, ApiError)
