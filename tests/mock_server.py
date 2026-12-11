"""An in-process HTTP server on 127.0.0.1 that replays scripted replies and records requests."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

KEY = "uno_test_example"

FIXTURES: dict[str, Any] = {
    "task_ready": {
        "id": "0193a5b2-7c41-7e2a-9f3d-5b8c1e6a4d20",
        "type": "turnstile",
        "status": "ready",
        "solution": {"token": "uno_test_9f2c41d07a8e4b6c93d15e0a7b2c8f64"},
        "createdAt": "2026-11-04T12:00:00Z",
        "finishedAt": "2026-11-04T12:00:01Z",
        "futureField": True,
    },
    "task_failed": {
        "id": "0193a5b2-7c41-7e2a-9f3d-5b8c1e6a4d21",
        "type": "turnstile",
        "status": "failed",
        "error": {
            "code": "TASK_TIMEOUT",
            "message": "The task could not be solved in time.",
            "docs": "https://solver.uno/en/docs/errors#task_timeout",
            "requestId": "req_test_2",
        },
        "createdAt": "2026-11-04T12:00:00Z",
        "finishedAt": "2026-11-04T12:02:00Z",
    },
    "error_envelope": {
        "error": {
            "code": "KEY_INVALID",
            "message": "The API key is not valid.",
            "docs": "https://solver.uno/en/docs/errors#key_invalid",
            "requestId": "req_test_1",
        }
    },
    "balance": {"balanceMilliCents": 1250000, "balanceUsd": "12.50", "currency": "USD"},
    "usage": {
        "from": "2026-11-01",
        "to": "2026-11-04",
        "days": [
            {"type": "turnstile", "solved": 120, "failed": 3, "costMilliCents": 12000, "costUsd": "0.12"}
        ],
    },
    "plans": {
        "plans": [
            {
                "id": "0190f1d2-7a3b-7c4d-8e5f-6a7b8c9d0e1f",
                "name": "1 Day Unlimited",
                "kind": "unlimited",
                "period": "daily",
                "priceMilliCents": 15000000,
                "priceUsd": "150.00",
                "discountPct": 0,
                "finalPriceMilliCents": 15000000,
                "finalPriceUsd": "150.00",
                "solvesPerMinute": 3500,
                "threadLimit": 1500,
                "rpsLimit": None,
                "dailySolveLimit": None,
                "includedSolves": 0,
                "allowedTypes": ["turnstile"],
                "priority": 0,
            }
        ],
        "generatedAt": "2026-11-04T12:00:00Z",
    },
}


def envelope(code: str, message: str, request_id: str, **extra: Any) -> dict[str, Any]:
    error = {
        "code": code,
        "message": message,
        "docs": f"https://solver.uno/en/docs/errors#{code.lower()}",
        "requestId": request_id,
    }
    error.update(extra)
    return {"error": error}


@dataclass
class Reply:
    status: int = 200
    body: Any = None  # dict -> JSON, str -> sent as is (text/html), None -> empty
    headers: dict[str, str] = field(default_factory=dict)
    delay: float = 0.0


def error_reply(status: int, code: str, message: str, request_id: str = "req_test_1", **kw: Any) -> Reply:
    headers = {"X-Request-Id": request_id}
    headers.update(kw.pop("headers", {}))
    return Reply(status, envelope(code, message, request_id, **kw), headers)


@dataclass
class Recorded:
    method: str
    path: str
    query: str
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body)


class MockServer:
    def __init__(self) -> None:
        self.requests: list[Recorded] = []
        self._routes: dict[tuple[str, str], list[Reply]] = {}
        self._lock = threading.Lock()
        mock = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def _handle(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                url = urlsplit(self.path)
                with mock._lock:
                    mock.requests.append(
                        Recorded(
                            self.command,
                            url.path,
                            url.query,
                            {k.lower(): v for k, v in self.headers.items()},
                            body,
                        )
                    )
                    replies = mock._routes.get((self.command, url.path))
                    if not replies:
                        reply = Reply(404, envelope("TASK_NOT_FOUND", "not found", "req_missing"))
                    else:
                        reply = replies.pop(0) if len(replies) > 1 else replies[0]
                if reply.delay:
                    time.sleep(reply.delay)
                if isinstance(reply.body, (dict, list)):
                    data, ctype = json.dumps(reply.body).encode(), "application/json"
                elif isinstance(reply.body, str):
                    data, ctype = reply.body.encode(), "text/html"
                else:
                    data, ctype = b"", None
                try:
                    self.send_response(reply.status)
                    if ctype and reply.status != 204:
                        self.send_header("Content-Type", ctype)
                    for k, v in reply.headers.items():
                        self.send_header(k, v)
                    if reply.status != 204:
                        self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    if reply.status != 204:
                        self.wfile.write(data)
                except OSError:
                    pass  # the client gave up (timeout tests)

            do_GET = do_POST = _handle

            def log_message(self, format: str, *args: Any) -> None:
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    def route(self, method: str, path: str, *replies: Reply) -> None:
        """Replies are used in order; the last one repeats."""
        self._routes[(method, path)] = list(replies)

    def start(self) -> MockServer:
        self._thread.start()
        return self

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
