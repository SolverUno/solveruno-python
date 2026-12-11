"""The solver.uno API client (standard library only)."""

from __future__ import annotations

import base64
import datetime as _dt
import http.client
import json
import os
import random
import threading
import time
import uuid
from collections.abc import Callable, Mapping
from typing import Any, Literal, TypeVar
from urllib.parse import quote, unquote, urlencode, urlsplit
from urllib.request import getproxies, proxy_bypass

from ._version import __version__
from .errors import (
    ApiError,
    ConfigurationError,
    NetworkError,
    SolverUnoError,
    TaskFailedError,
    error_class,
)
from .models import Balance, ErrorDetail, PublicPlans, Task, Usage
from .tasks import TaskRequest

__all__ = ["Client", "DEFAULT_BASE_URL", "USER_AGENT"]

DEFAULT_BASE_URL = "https://api.solver.uno"
USER_AGENT = f"solveruno-python/{__version__}"

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
_RETRY_STATUSES = {500, 502, 503, 504}
_MAX_RETRY_AFTER = 60

T = TypeVar("T")


class Client:
    """Client for the solver.uno API.

    Safe to share across threads; each thread keeps its own keep-alive connection.

    :param api_key: the API key; defaults to the ``SOLVER_UNO_KEY`` environment variable.
    :param base_url: API origin, ``https://`` (``http://`` only for localhost).
    :param timeout: seconds per HTTP attempt; sized for ``wait`` = 120 plus margin.
    :param max_retries: retries after the first attempt; 0 disables retries.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 130.0,
        max_retries: int = 3,
    ) -> None:
        key = (api_key or "").strip() or os.environ.get("SOLVER_UNO_KEY", "").strip()
        if not key:
            raise ConfigurationError(
                "no API key: pass api_key=... or set the SOLVER_UNO_KEY environment variable"
            )
        if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0:
            raise ConfigurationError("timeout must be a positive number of seconds")
        if not isinstance(max_retries, int) or isinstance(max_retries, bool) or max_retries < 0:
            raise ConfigurationError("max_retries must be a non-negative integer")

        base_url = base_url.strip().rstrip("/")
        parts = urlsplit(base_url)
        try:
            host, port = parts.hostname, parts.port
        except ValueError as exc:
            raise ConfigurationError(f"invalid base_url: {base_url!r}") from exc
        if not host or parts.query or parts.fragment or parts.username or parts.password:
            raise ConfigurationError(f"invalid base_url: {base_url!r}")
        # The key must never travel in clear text; plain http is for local tests only.
        if parts.scheme != "https" and not (parts.scheme == "http" and host in _LOCAL_HOSTS):
            raise ConfigurationError("base_url must use https:// (http:// only for localhost)")

        self._api_key = key
        self.base_url = base_url
        self.timeout = float(timeout)
        self.max_retries = max_retries
        self._scheme = parts.scheme
        self._host = host
        self._port = port
        self._prefix = parts.path
        self._local = threading.local()
        self._sleep: Callable[[float], None] = time.sleep

    def __repr__(self) -> str:
        return f"Client(base_url={self.base_url!r}, api_key='***')"

    def __enter__(self) -> Client:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        """Close the calling thread's connection. The client stays usable."""
        self._drop_connection()

    # API methods

    def solve(
        self,
        task: TaskRequest | str,
        params: Mapping[str, Any] | None = None,
        *,
        wait: int | None = None,
        idempotency_key: str | None = None,
    ) -> Task:
        """Solve one captcha; the request stays open until the task is finished.

        Pass a builder (``Turnstile(...)``) or a type string plus a parameter map.
        Returns the ready task; raises :class:`TaskFailedError` for a failed one.
        """
        if isinstance(task, str):
            if not task.strip():
                raise ConfigurationError("task type must be a non-empty string")
            body = {"type": task}
            body.update({k: v for k, v in (params or {}).items() if k != "type" and v is not None})
        elif isinstance(task, TaskRequest):
            if params is not None:
                raise ConfigurationError("params is only accepted together with a type string")
            body = task.to_params()
        else:
            raise ConfigurationError("task must be a builder from solveruno.tasks or a type string")

        query = None
        if wait is not None:
            if not isinstance(wait, int) or isinstance(wait, bool) or not 1 <= wait <= 120:
                raise ConfigurationError("wait must be an integer from 1 to 120")
            query = {"wait": str(wait)}

        if idempotency_key is None:
            idempotency_key = str(uuid.uuid4())
        elif not (
            isinstance(idempotency_key, str)
            and 1 <= len(idempotency_key) <= 128
            and all(0x20 <= ord(c) <= 0x7E for c in idempotency_key)
        ):
            raise ConfigurationError("idempotency_key must be 1 to 128 printable ASCII characters")

        data = self._request(
            "POST", "/v1/solve", query=query, body=body, idempotency_key=idempotency_key
        )
        result = _decode(data, Task.from_dict)
        if result.status == "failed":
            raise TaskFailedError(result, idempotency_key)
        return result

    def get_task(self, task_id: str) -> Task:
        """Fetch a task in any status, including ``failed``, without raising for it."""
        data = self._request("GET", f"/v1/tasks/{_task_path(task_id)}")
        return _decode(data, Task.from_dict)

    def report_task(self, task_id: str, verdict: Literal["good", "incorrect"]) -> None:
        """Tell whether the target site accepted (``good``) or rejected (``incorrect``) a solution."""
        if verdict not in ("good", "incorrect"):
            raise ConfigurationError("verdict must be 'good' or 'incorrect'")
        self._request("POST", f"/v1/tasks/{_task_path(task_id)}/report", body={"verdict": verdict})

    def get_balance(self) -> Balance:
        return _decode(self._request("GET", "/v1/balance"), Balance.from_dict)

    def get_usage(
        self,
        from_: _dt.date | str,
        to: _dt.date | str,
        *,
        group_by: Literal["day", "type", "key"] | None = None,
    ) -> Usage:
        """Usage for an inclusive UTC date range of at most 90 days."""
        query = {"from": _date_text(from_), "to": _date_text(to)}
        if group_by is not None:
            query["groupBy"] = group_by
        return _decode(self._request("GET", "/v1/usage", query=query), Usage.from_dict)

    def get_public_plans(self) -> PublicPlans:
        """Public plan catalogue; sent without the key."""
        data = self._request("GET", "/v1/public/plans", auth=False)
        return _decode(data, PublicPlans.from_dict)

    # Transport

    def _request(
        self,
        method: str,
        path: str,
        *,
        query: Mapping[str, str] | None = None,
        body: Mapping[str, Any] | None = None,
        auth: bool = True,
        idempotency_key: str | None = None,
    ) -> bytes:
        target = self._prefix + path + ("?" + urlencode(query) if query else "")
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        if auth:
            headers["Authorization"] = f"Bearer {self._api_key}"
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        payload = None
        if body is not None:
            payload = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"

        attempt = 0
        while True:
            error: ApiError | NetworkError
            try:
                status, resp_headers, raw = self._send(method, target, headers, payload)
            except NetworkError as exc:
                exc.idempotency_key = idempotency_key
                error = exc
            else:
                if 200 <= status < 300:
                    return raw
                error = _api_error(status, resp_headers, raw, idempotency_key)

            delay = self._retry_delay(error, attempt)
            if delay is None:
                raise error
            self._sleep(delay)
            attempt += 1

    def _retry_delay(self, error: ApiError | NetworkError, attempt: int) -> float | None:
        if attempt >= self.max_retries:
            return None
        retry_after = None
        if isinstance(error, ApiError):
            retryable = error.status in _RETRY_STATUSES or (
                error.status == 429 and error.code != "DAILY_LIMIT_REACHED"
            )
            if not retryable:
                return None
            retry_after = error.retry_after
        if retry_after is not None and retry_after > _MAX_RETRY_AFTER:
            return None
        base = float(retry_after) if retry_after is not None else float(min(2**attempt, 16))
        return base + random.uniform(0, base)

    def _send(
        self, method: str, target: str, headers: dict[str, str], payload: bytes | None
    ) -> tuple[int, http.client.HTTPMessage, bytes]:
        for fresh in (False, True):
            conn = self._connection()
            reused = conn.sock is not None
            try:
                conn.request(method, target, body=payload, headers=headers)
                response = conn.getresponse()
                raw = response.read()
            except TimeoutError as exc:
                self._drop_connection()
                raise NetworkError(
                    f"request timed out after {self.timeout:g} s", timeout=True, cause=exc
                ) from exc
            except (ConnectionResetError, BrokenPipeError, http.client.RemoteDisconnected) as exc:
                self._drop_connection()
                # A kept-alive connection the server already closed: reconnect once.
                if reused and not fresh:
                    continue
                raise NetworkError(f"connection failed: {exc}", cause=exc) from exc
            except (OSError, http.client.HTTPException) as exc:
                self._drop_connection()
                raise NetworkError(f"connection failed: {exc}", cause=exc) from exc
            if response.will_close:
                self._drop_connection()
            return response.status, response.headers, raw
        raise AssertionError("unreachable")

    def _connection(self) -> http.client.HTTPConnection:
        conn: http.client.HTTPConnection | None = getattr(self._local, "conn", None)
        if conn is None:
            conn = self._new_connection()
            self._local.conn = conn
        return conn

    def _new_connection(self) -> http.client.HTTPConnection:
        if self._scheme == "http":
            return http.client.HTTPConnection(self._host, self._port, timeout=self.timeout)
        proxy = getproxies().get("https")
        if proxy and not proxy_bypass(self._host):
            # Honour HTTPS_PROXY (CONNECT tunnel), as urllib would.
            p = urlsplit(proxy if "://" in proxy else "http://" + proxy)
            conn = http.client.HTTPSConnection(p.hostname, p.port or 8080, timeout=self.timeout)
            tunnel_headers = {}
            if p.username:
                creds = f"{unquote(p.username)}:{unquote(p.password or '')}".encode()
                tunnel_headers["Proxy-Authorization"] = "Basic " + base64.b64encode(creds).decode()
            conn.set_tunnel(self._host, self._port, headers=tunnel_headers)
            return conn
        return http.client.HTTPSConnection(self._host, self._port, timeout=self.timeout)

    def _drop_connection(self) -> None:
        conn = getattr(self._local, "conn", None)
        self._local.conn = None
        if conn is not None:
            conn.close()


def _task_path(task_id: str) -> str:
    if not isinstance(task_id, str) or not task_id.strip():
        raise ConfigurationError("task_id must be a non-empty string")
    return quote(task_id, safe="")


def _date_text(value: _dt.date | str) -> str:
    if isinstance(value, _dt.datetime):
        if value.tzinfo is not None:
            value = value.astimezone(_dt.timezone.utc)
        return value.date().isoformat()
    if isinstance(value, _dt.date):
        return value.isoformat()
    if isinstance(value, str):
        return value
    raise ConfigurationError("dates must be datetime.date or 'YYYY-MM-DD' strings")


def _decode(raw: bytes, factory: Callable[[dict[str, Any]], T]) -> T:
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise TypeError("not a JSON object")
        return factory(data)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise SolverUnoError(f"unexpected response from the API: {exc}") from exc


def _api_error(
    status: int, headers: http.client.HTTPMessage, raw: bytes, idempotency_key: str | None
) -> ApiError:
    text = raw.decode("utf-8", errors="replace")
    body: Any = text
    detail: ErrorDetail | None = None
    try:
        body = json.loads(text)
    except ValueError:
        pass
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        try:
            detail = ErrorDetail.from_dict(body["error"])
        except (KeyError, TypeError, AttributeError):
            detail = None

    retry_after = None
    header = (headers.get("Retry-After") or "").strip()
    if header.isascii() and header.isdigit():
        retry_after = int(header)

    if detail is not None:
        message = detail.message
    else:
        try:
            message = http.HTTPStatus(status).phrase
        except ValueError:
            message = "unexpected status"

    return error_class(status)(
        status,
        detail.code if detail else None,
        message,
        request_id=(detail.request_id if detail else None) or headers.get("X-Request-Id"),
        docs=detail.docs if detail else None,
        fields=detail.fields if detail else None,
        retry_after=retry_after,
        body=body,
        idempotency_key=idempotency_key,
    )
