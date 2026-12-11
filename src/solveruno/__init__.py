"""Python SDK for the solver.uno captcha solving API.

    import solveruno
    from solveruno.tasks import Turnstile

    client = solveruno.Client()  # reads SOLVER_UNO_KEY
    task = client.solve(Turnstile(website_url="https://example.com/login",
                                  website_key="0x4AAAAAAAXXXXXXXXXXXXXX"))
    print(task.solution.token)
"""

from . import tasks
from ._version import __version__
from .client import DEFAULT_BASE_URL, USER_AGENT, Client
from .errors import (
    ApiError,
    AuthenticationError,
    ConfigurationError,
    InsufficientFundsError,
    NetworkError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    SolverUnoError,
    TaskFailedError,
    ValidationError,
)
from .models import (
    TASK_TYPES,
    Balance,
    ErrorCode,
    ErrorDetail,
    FieldError,
    Plan,
    PublicPlans,
    Solution,
    Task,
    TaskType,
    Usage,
    UsageRow,
)
from .tasks import TaskRequest

__all__ = [
    "__version__",
    "Client",
    "DEFAULT_BASE_URL",
    "USER_AGENT",
    "tasks",
    "TaskRequest",
    "TaskType",
    "TASK_TYPES",
    "ErrorCode",
    "Task",
    "Solution",
    "ErrorDetail",
    "FieldError",
    "Balance",
    "Usage",
    "UsageRow",
    "Plan",
    "PublicPlans",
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
