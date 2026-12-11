"""Response types. Unknown fields are ignored and unknown enum values are kept as strings."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

__all__ = [
    "TaskType",
    "TASK_TYPES",
    "ErrorCode",
    "FieldError",
    "ErrorDetail",
    "Solution",
    "Task",
    "Balance",
    "UsageRow",
    "Usage",
    "Plan",
    "PublicPlans",
]


class TaskType(str, Enum):
    """The 16 captcha types accepted by ``POST /v1/solve``."""

    RECAPTCHA_V2 = "recaptcha-v2"
    RECAPTCHA_V3 = "recaptcha-v3"
    RECAPTCHA_MOBILE = "recaptcha-mobile"
    HCAPTCHA = "hcaptcha"
    TURNSTILE = "turnstile"
    GEETEST_V3 = "geetest-v3"
    GEETEST_V4 = "geetest-v4"
    FUNCAPTCHA = "funcaptcha"
    DATADOME = "datadome"
    CLOUDFLARE_CHALLENGE = "cloudflare-challenge"
    AWS_WAF = "aws-waf"
    MTCAPTCHA = "mtcaptcha"
    AKAMAI = "akamai"
    IMPERVA = "imperva"
    KASADA = "kasada"
    IMAGE_TO_TEXT = "image-to-text"

    def __str__(self) -> str:
        return self.value


TASK_TYPES: tuple[str, ...] = tuple(t.value for t in TaskType)


class ErrorCode:
    """Stable error codes. ``code`` attributes are plain strings, so new codes never break decoding."""

    KEY_INVALID = "KEY_INVALID"
    KEY_REVOKED = "KEY_REVOKED"
    KEY_EXPIRED = "KEY_EXPIRED"
    IP_NOT_ALLOWED = "IP_NOT_ALLOWED"
    SCOPE_MISSING = "SCOPE_MISSING"
    RATE_LIMITED = "RATE_LIMITED"
    DAILY_LIMIT_REACHED = "DAILY_LIMIT_REACHED"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    BALANCE_INSUFFICIENT = "BALANCE_INSUFFICIENT"
    TYPE_DISABLED = "TYPE_DISABLED"
    NO_PROVIDER = "NO_PROVIDER"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    TASK_NOT_FOUND = "TASK_NOT_FOUND"
    TASK_TIMEOUT = "TASK_TIMEOUT"
    MAINTENANCE = "MAINTENANCE"
    INTERNAL_ERROR = "INTERNAL_ERROR"


@dataclass(frozen=True)
class FieldError:
    field: str
    message: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> FieldError:
        return cls(field=str(d.get("field", "")), message=str(d.get("message", "")))


@dataclass(frozen=True)
class ErrorDetail:
    code: str
    message: str
    docs: str | None = None
    request_id: str | None = None
    fields: list[FieldError] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ErrorDetail:
        return cls(
            code=d["code"],
            message=d.get("message", ""),
            docs=d.get("docs"),
            request_id=d.get("requestId"),
            fields=[FieldError.from_dict(f) for f in d.get("fields") or []],
        )


class Solution:
    """The solved answer. Its fields depend on the captcha type, so the raw object is kept.

    A sandbox key returns ``{"token": "uno_test_..."}`` for every type.
    """

    __slots__ = ("raw",)

    def __init__(self, raw: dict[str, Any]) -> None:
        self.raw = raw

    def _str(self, name: str) -> str | None:
        value = self.raw.get(name)
        return value if isinstance(value, str) else None

    def _map(self, name: str) -> dict[str, str] | None:
        value = self.raw.get(name)
        return value if isinstance(value, dict) else None

    @property
    def token(self) -> str | None:
        return self._str("token")

    @property
    def user_agent(self) -> str | None:
        return self._str("userAgent")

    @property
    def challenge(self) -> str | None:
        return self._str("challenge")

    @property
    def validate(self) -> str | None:
        return self._str("validate")

    @property
    def seccode(self) -> str | None:
        return self._str("seccode")

    @property
    def captcha_id(self) -> str | None:
        return self._str("captcha_id")

    @property
    def lot_number(self) -> str | None:
        return self._str("lot_number")

    @property
    def pass_token(self) -> str | None:
        return self._str("pass_token")

    @property
    def gen_time(self) -> str | None:
        return self._str("gen_time")

    @property
    def captcha_output(self) -> str | None:
        return self._str("captcha_output")

    @property
    def cookie(self) -> str | None:
        return self._str("cookie")

    @property
    def cookies(self) -> dict[str, str] | None:
        return self._map("cookies")

    @property
    def headers(self) -> dict[str, str] | None:
        return self._map("headers")

    @property
    def text(self) -> str | None:
        return self._str("text")

    def __repr__(self) -> str:
        return f"Solution({self.raw!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Solution) and other.raw == self.raw


@dataclass(frozen=True)
class Task:
    id: str
    type: str
    status: str
    created_at: str
    solution: Solution | None = None
    error: ErrorDetail | None = None
    finished_at: str | None = None
    cost_milli_cents: int | None = None
    cost_usd: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Task:
        solution = d.get("solution")
        error = d.get("error")
        return cls(
            id=d["id"],
            type=d["type"],
            status=d["status"],
            created_at=d["createdAt"],
            solution=Solution(solution) if isinstance(solution, dict) else None,
            error=ErrorDetail.from_dict(error) if isinstance(error, dict) else None,
            finished_at=d.get("finishedAt"),
            cost_milli_cents=d.get("costMilliCents"),
            cost_usd=d.get("costUsd"),
        )


@dataclass(frozen=True)
class Balance:
    """Money is kept as integer milli-cents (1 USD = 100000) and as decimal USD text."""

    balance_milli_cents: int
    balance_usd: str
    currency: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Balance:
        return cls(
            balance_milli_cents=d["balanceMilliCents"],
            balance_usd=d["balanceUsd"],
            currency=d["currency"],
        )


@dataclass(frozen=True)
class UsageRow:
    solved: int
    failed: int
    cost_milli_cents: int
    cost_usd: str
    date: str | None = None
    type: str | None = None
    key_id: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> UsageRow:
        return cls(
            solved=d["solved"],
            failed=d["failed"],
            cost_milli_cents=d["costMilliCents"],
            cost_usd=d["costUsd"],
            date=d.get("date"),
            type=d.get("type"),
            key_id=d.get("keyId"),
        )


@dataclass(frozen=True)
class Usage:
    from_: str
    to: str
    days: list[UsageRow]

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Usage:
        return cls(from_=d["from"], to=d["to"], days=[UsageRow.from_dict(r) for r in d["days"]])


@dataclass(frozen=True)
class Plan:
    id: str
    name: str
    kind: str
    period: str | None
    price_milli_cents: int
    price_usd: str
    discount_pct: int
    final_price_milli_cents: int
    final_price_usd: str
    solves_per_minute: int | None
    thread_limit: int | None
    rps_limit: int | None
    daily_solve_limit: int | None
    included_solves: int
    allowed_types: list[str] | None
    priority: int

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Plan:
        return cls(
            id=d["id"],
            name=d["name"],
            kind=d["kind"],
            period=d.get("period"),
            price_milli_cents=d["priceMilliCents"],
            price_usd=d["priceUsd"],
            discount_pct=d["discountPct"],
            final_price_milli_cents=d["finalPriceMilliCents"],
            final_price_usd=d["finalPriceUsd"],
            solves_per_minute=d.get("solvesPerMinute"),
            thread_limit=d.get("threadLimit"),
            rps_limit=d.get("rpsLimit"),
            daily_solve_limit=d.get("dailySolveLimit"),
            included_solves=d.get("includedSolves", 0),
            allowed_types=d.get("allowedTypes"),
            priority=d.get("priority", 0),
        )


@dataclass(frozen=True)
class PublicPlans:
    plans: list[Plan]
    generated_at: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> PublicPlans:
        return cls(plans=[Plan.from_dict(p) for p in d["plans"]], generated_at=d["generatedAt"])
