from __future__ import annotations

import datetime as dt
import os
import re
import socket
import time
import unittest
from unittest import mock

import solveruno
from mock_server import FIXTURES, KEY, MockServer, Reply, error_reply
from solveruno.tasks import Turnstile

UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
TURNSTILE = Turnstile(website_url="https://example.com/login", website_key="0x4AAAAAAAXXXXXXXXXXXXXX")
TURNSTILE_BODY = b'{"type":"turnstile","websiteURL":"https://example.com/login","websiteKey":"0x4AAAAAAAXXXXXXXXXXXXXX"}'


class ClientTest(unittest.TestCase):
    def setUp(self) -> None:
        self.server = MockServer().start()
        self.addCleanup(self.server.stop)

    def client(self, **kw: object) -> solveruno.Client:
        client = solveruno.Client(KEY, base_url=self.server.url, **kw)  # type: ignore[arg-type]
        self.addCleanup(client.close)
        return client

    def no_sleep(self, client: solveruno.Client) -> list[float]:
        slept: list[float] = []
        client._sleep = slept.append
        return slept

    # T1
    def test_solve_success(self) -> None:
        self.server.route("POST", "/v1/solve", Reply(200, FIXTURES["task_ready"]))
        client = self.client()
        task = client.solve(TURNSTILE)

        self.assertEqual(len(self.server.requests), 1)
        req = self.server.requests[0]
        self.assertEqual((req.method, req.path, req.query), ("POST", "/v1/solve", ""))
        self.assertEqual(req.headers["authorization"], f"Bearer {KEY}")
        self.assertEqual(req.headers["user-agent"], "solveruno-python/0.1.0")
        self.assertEqual(req.headers["content-type"], "application/json")
        self.assertEqual(req.headers["accept"], "application/json")
        self.assertRegex(req.headers["idempotency-key"], UUID4)
        self.assertEqual(req.body, TURNSTILE_BODY)
        self.assertEqual(task.status, "ready")
        self.assertEqual(task.solution.token, "uno_test_9f2c41d07a8e4b6c93d15e0a7b2c8f64")
        self.assertEqual(task.created_at, "2026-11-04T12:00:00Z")
        self.assertIsNone(task.cost_milli_cents)

        client.solve(TURNSTILE, wait=30)
        self.assertEqual(self.server.requests[1].query, "wait=30")

        # The raw form produces the same body.
        client.solve(
            "turnstile",
            {"websiteURL": "https://example.com/login", "websiteKey": "0x4AAAAAAAXXXXXXXXXXXXXX", "action": None},
        )
        self.assertEqual(self.server.requests[2].body, TURNSTILE_BODY)

    # T2
    def test_solve_task_failed(self) -> None:
        self.server.route("POST", "/v1/solve", Reply(200, FIXTURES["task_failed"]))
        with self.assertRaises(solveruno.TaskFailedError) as ctx:
            self.client().solve(TURNSTILE)
        err = ctx.exception
        self.assertEqual(err.code, "TASK_TIMEOUT")
        self.assertEqual(err.task.id, "0193a5b2-7c41-7e2a-9f3d-5b8c1e6a4d21")
        self.assertEqual(err.task.error.request_id, "req_test_2")
        self.assertRegex(err.idempotency_key, UUID4)
        self.assertEqual(len(self.server.requests), 1)

    # T3
    def test_auth_error(self) -> None:
        self.server.route("POST", "/v1/solve", Reply(401, FIXTURES["error_envelope"], {"X-Request-Id": "req_test_1"}))
        client = self.client()
        with self.assertRaises(solveruno.AuthenticationError) as ctx:
            client.solve(TURNSTILE)
        err = ctx.exception
        self.assertEqual(err.status, 401)
        self.assertEqual(err.code, "KEY_INVALID")
        self.assertEqual(err.request_id, "req_test_1")
        self.assertEqual(err.docs, "https://solver.uno/en/docs/errors#key_invalid")
        self.assertEqual(err.body, FIXTURES["error_envelope"])
        self.assertEqual(str(err), "401 KEY_INVALID: The API key is not valid. (request req_test_1)")
        self.assertEqual(len(self.server.requests), 1)
        for text in (str(err), repr(err), repr(client)):
            self.assertNotIn(KEY, text)
        self.assertIn("***", repr(client))

    # T4
    def test_validation_error(self) -> None:
        self.server.route(
            "POST",
            "/v1/solve",
            error_reply(400, "VALIDATION_FAILED", "Invalid request.", fields=[{"field": "websiteKey", "message": "is required"}]),
        )
        with self.assertRaises(solveruno.ValidationError) as ctx:
            self.client().solve("turnstile", {"websiteURL": "https://example.com/login"})
        self.assertEqual(ctx.exception.fields, [solveruno.FieldError("websiteKey", "is required")])
        self.assertEqual(len(self.server.requests), 1)

    # T5
    def test_balance_error(self) -> None:
        self.server.route("POST", "/v1/solve", error_reply(402, "BALANCE_INSUFFICIENT", "The balance is too low."))
        with self.assertRaises(solveruno.InsufficientFundsError) as ctx:
            self.client().solve(TURNSTILE)
        self.assertEqual(ctx.exception.code, "BALANCE_INSUFFICIENT")
        self.assertEqual(len(self.server.requests), 1)

    # T6 (real clock)
    def test_rate_limit_retry_after(self) -> None:
        self.server.route(
            "POST",
            "/v1/solve",
            error_reply(429, "RATE_LIMITED", "Too many requests.", headers={"Retry-After": "1"}),
            Reply(200, FIXTURES["task_ready"]),
        )
        started = time.monotonic()
        task = self.client().solve(TURNSTILE)
        self.assertGreaterEqual(time.monotonic() - started, 1.0)
        self.assertEqual(task.status, "ready")
        self.assertEqual(len(self.server.requests), 2)
        keys = {r.headers["idempotency-key"] for r in self.server.requests}
        self.assertEqual(len(keys), 1)

    # T7
    def test_daily_limit_not_retried(self) -> None:
        self.server.route(
            "POST",
            "/v1/solve",
            error_reply(429, "DAILY_LIMIT_REACHED", "Daily limit reached.", headers={"Retry-After": "1"}),
        )
        with self.assertRaises(solveruno.RateLimitError) as ctx:
            self.client().solve(TURNSTILE)
        self.assertEqual(ctx.exception.code, "DAILY_LIMIT_REACHED")
        self.assertEqual(ctx.exception.retry_after, 1)
        self.assertEqual(len(self.server.requests), 1)

    # T8
    def test_server_error_exhausted(self) -> None:
        self.server.route("POST", "/v1/solve", error_reply(500, "INTERNAL_ERROR", "Something went wrong."))
        client = self.client(max_retries=2)
        slept = self.no_sleep(client)
        with self.assertRaises(solveruno.ServerError) as ctx:
            client.solve(TURNSTILE)
        self.assertEqual(ctx.exception.code, "INTERNAL_ERROR")
        self.assertEqual(len(self.server.requests), 3)
        # Exponential backoff with jitter: 1..2 s, then 2..4 s.
        self.assertEqual(len(slept), 2)
        self.assertTrue(1 <= slept[0] <= 2 and 2 <= slept[1] <= 4, slept)

    def test_retry_after_over_60_raises_at_once(self) -> None:
        self.server.route("POST", "/v1/solve", error_reply(503, "MAINTENANCE", "Down.", headers={"Retry-After": "120"}))
        client = self.client()
        slept = self.no_sleep(client)
        with self.assertRaises(solveruno.ServerError) as ctx:
            client.solve(TURNSTILE)
        self.assertEqual(ctx.exception.retry_after, 120)
        self.assertEqual((len(self.server.requests), slept), (1, []))

    # T9
    def test_timeout(self) -> None:
        self.server.route("POST", "/v1/solve", Reply(200, FIXTURES["task_ready"], delay=2))
        started = time.monotonic()
        with self.assertRaises(solveruno.NetworkError) as ctx:
            self.client(timeout=0.5, max_retries=0).solve(TURNSTILE)
        self.assertLess(time.monotonic() - started, 2)
        self.assertTrue(ctx.exception.timeout)
        self.assertIsNotNone(ctx.exception.__cause__)
        self.assertRegex(ctx.exception.idempotency_key, UUID4)

    # T10
    def test_idempotency_key_reuse(self) -> None:
        self.server.route(
            "POST",
            "/v1/solve",
            error_reply(503, "NO_PROVIDER", "No provider.", headers={"Retry-After": "0"}),
            Reply(200, FIXTURES["task_ready"]),
        )
        client = self.client()
        client.solve(TURNSTILE)
        first, second = self.server.requests
        self.assertEqual(first.headers["idempotency-key"], second.headers["idempotency-key"])

        client.solve(TURNSTILE)
        self.assertNotEqual(self.server.requests[2].headers["idempotency-key"], first.headers["idempotency-key"])

        client.solve(TURNSTILE, idempotency_key="order-42")
        self.assertEqual(self.server.requests[3].headers["idempotency-key"], "order-42")

    # T11
    def test_connection_refused(self) -> None:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        client = solveruno.Client(KEY, base_url=f"http://127.0.0.1:{port}", max_retries=0)
        with self.assertRaises(solveruno.NetworkError) as ctx:
            client.get_balance()
        self.assertFalse(ctx.exception.timeout)

    # T12
    def test_get_task(self) -> None:
        failed = FIXTURES["task_failed"]
        self.server.route("GET", f"/v1/tasks/{failed['id']}", Reply(200, failed))
        self.server.route("GET", "/v1/tasks/missing", error_reply(404, "TASK_NOT_FOUND", "Task not found."))
        client = self.client()
        task = client.get_task(failed["id"])
        self.assertEqual((task.status, task.error.code), ("failed", "TASK_TIMEOUT"))
        with self.assertRaises(solveruno.NotFoundError) as ctx:
            client.get_task("missing")
        self.assertEqual(ctx.exception.code, "TASK_NOT_FOUND")

    # T13
    def test_report_task(self) -> None:
        task_id = FIXTURES["task_ready"]["id"]
        self.server.route("POST", f"/v1/tasks/{task_id}/report", Reply(204))
        self.assertIsNone(self.client().report_task(task_id, "good"))
        (req,) = self.server.requests
        self.assertEqual((req.method, req.path), ("POST", f"/v1/tasks/{task_id}/report"))
        self.assertEqual(req.body, b'{"verdict":"good"}')
        with self.assertRaises(solveruno.ConfigurationError):
            self.client().report_task(task_id, "maybe")  # type: ignore[arg-type]

    # T14
    def test_account_and_plans(self) -> None:
        self.server.route("GET", "/v1/balance", Reply(200, FIXTURES["balance"]))
        self.server.route("GET", "/v1/usage", Reply(200, FIXTURES["usage"]))
        self.server.route("GET", "/v1/public/plans", Reply(200, FIXTURES["plans"]))
        client = self.client()

        balance = client.get_balance()
        self.assertEqual((balance.balance_milli_cents, balance.balance_usd, balance.currency), (1250000, "12.50", "USD"))

        usage = client.get_usage(dt.date(2026, 11, 1), "2026-11-04", group_by="type")
        self.assertEqual(self.server.requests[1].query, "from=2026-11-01&to=2026-11-04&groupBy=type")
        self.assertEqual((usage.from_, usage.to), ("2026-11-01", "2026-11-04"))
        row = usage.days[0]
        self.assertEqual((row.type, row.solved, row.failed, row.cost_milli_cents, row.cost_usd, row.date),
                         ("turnstile", 120, 3, 12000, "0.12", None))

        plans = client.get_public_plans()
        self.assertNotIn("authorization", self.server.requests[2].headers)
        plan = plans.plans[0]
        self.assertEqual(plans.generated_at, "2026-11-04T12:00:00Z")
        self.assertEqual((plan.kind, plan.period, plan.final_price_milli_cents), ("unlimited", "daily", 15000000))
        self.assertIsNone(plan.rps_limit)
        self.assertIsNone(plan.daily_solve_limit)
        self.assertEqual(plan.allowed_types, ["turnstile"])

    def test_plans_unavailable(self) -> None:
        self.server.route("GET", "/v1/public/plans", Reply(503, {"error": "unavailable"}))
        with self.assertRaises(solveruno.ServerError) as ctx:
            self.client(max_retries=0).get_public_plans()
        self.assertIsNone(ctx.exception.code)
        self.assertEqual(ctx.exception.body, {"error": "unavailable"})

    # T15
    def test_configuration(self) -> None:
        with mock.patch.dict(os.environ, {"SOLVER_UNO_KEY": "uno_test_from_env"}):
            self.assertEqual(solveruno.Client()._api_key, "uno_test_from_env")
            self.assertEqual(solveruno.Client(" uno_test_arg ")._api_key, "uno_test_arg")
            self.assertEqual(solveruno.Client("   ")._api_key, "uno_test_from_env")
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(solveruno.ConfigurationError):
                solveruno.Client()
        self.assertEqual(self.server.requests, [])

        with self.assertRaises(solveruno.ConfigurationError):
            solveruno.Client(KEY, base_url="http://example.com")
        client = solveruno.Client(KEY, base_url=self.server.url + "/")
        self.assertEqual(client.base_url, self.server.url)
        self.assertEqual(solveruno.Client(KEY).base_url, "https://api.solver.uno")

        for wait in (0, 121):
            with self.assertRaises(solveruno.ConfigurationError):
                client.solve(TURNSTILE, wait=wait)
        with self.assertRaises(solveruno.ConfigurationError):
            client.solve(TURNSTILE, idempotency_key="k" * 129)
        with self.assertRaises(solveruno.ConfigurationError):
            client.solve("", {})
        self.assertEqual(self.server.requests, [])

    # T17
    def test_non_json_error(self) -> None:
        html = "<html><body>502 Bad Gateway</body></html>"
        self.server.route("POST", "/v1/solve", Reply(502, html))
        with self.assertRaises(solveruno.ServerError) as ctx:
            self.client(max_retries=0).solve(TURNSTILE)
        self.assertIsNone(ctx.exception.code)
        self.assertEqual(ctx.exception.body, html)
        self.assertEqual(ctx.exception.status, 502)

    def test_invalid_success_body(self) -> None:
        self.server.route("GET", "/v1/balance", Reply(200, "not json"))
        with self.assertRaises(solveruno.SolverUnoError) as ctx:
            self.client().get_balance()
        self.assertIs(type(ctx.exception), solveruno.SolverUnoError)

    def test_keep_alive_reuses_connection(self) -> None:
        self.server.route("GET", "/v1/balance", Reply(200, FIXTURES["balance"]))
        client = self.client()
        client.get_balance()
        first_sock = client._local.conn.sock
        client.get_balance()
        self.assertIs(client._local.conn.sock, first_sock)


if __name__ == "__main__":
    unittest.main()
