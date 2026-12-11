# solver.uno Python SDK

Solve reCAPTCHA, hCaptcha, Turnstile, GeeTest and 12 more captcha types with one request.

[![CI](https://github.com/SolverUno/solveruno-python/actions/workflows/ci.yml/badge.svg)](https://github.com/SolverUno/solveruno-python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-94DB08.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](https://www.python.org/)

## What is solver.uno

[solver.uno](https://solver.uno) is a captcha solving API. One request solves one captcha: `POST /v1/solve` keeps the
connection open until the task is finished (up to 120 seconds), so there is no polling. You pay per solved task from
a prepaid balance; failed and timed-out tasks cost nothing, and `uno_test_` sandbox keys are free.

## Install

```bash
pip install "git+https://github.com/SolverUno/solveruno-python@v0.1.0"
```

Requires Python 3.10 or newer. No dependencies: the SDK uses only the standard library.
A release on PyPI is planned; until then install from this repository.

## Quick start (sandbox)

```bash
export SOLVER_UNO_KEY=uno_test_...          # PowerShell: $env:SOLVER_UNO_KEY = "uno_test_..."
```

```python
import solveruno
from solveruno.tasks import Turnstile

client = solveruno.Client()  # reads SOLVER_UNO_KEY

task = client.solve(Turnstile(
    website_url="https://example.com/login",
    website_key="0x4AAAAAAAXXXXXXXXXXXXXX",
))
print(task.solution.token)
```

A sandbox key is validated like a live key but never reaches a solver: after about a second it returns a `ready`
task whose `token` is a placeholder starting with `uno_test_`, for every captcha type, and it costs nothing. Switch to
a `uno_live_` key to solve for real; nothing else changes.

More runnable scripts are in [`examples/`](examples): [`quickstart.py`](examples/quickstart.py) and one file per
captcha type.

## Usage

### Builders or raw parameters

Every captcha type has a typed builder in `solveruno.tasks`. The raw form (type string plus a parameter map with the
wire names) sends exactly the same request:

```python
task = client.solve("turnstile", {
    "websiteURL": "https://example.com/login",
    "websiteKey": "0x4AAAAAAAXXXXXXXXXXXXXX",
})
```

### Wait time

By default the server waits up to 120 seconds for the solution. Set `wait` (1 to 120 seconds) to cap it:

```python
task = client.solve(Turnstile(website_url=url, website_key=key), wait=60)
```

### Idempotency key

Every `solve` call sends an `Idempotency-Key` header. The SDK generates a random UUID per call and reuses it on each
retry of that call, so a retried request never creates a second task. Pass your own key to make the operation
repeatable across processes; the server remembers it for 24 hours:

```python
task = client.solve(Turnstile(website_url=url, website_key=key), idempotency_key="order-42")
```

### Reading the solution

The fields of a solution depend on the captcha type; `task.solution.raw` keeps the whole object:

```python
solution = task.solution
solution.token        # reCAPTCHA, hCaptcha, Turnstile, FunCaptcha, MTCaptcha (and every type in the sandbox)
solution.cookies      # {"cf_clearance": "..."} for cloudflare-challenge, akamai, imperva
solution.cookie       # datadome, aws-waf
solution.user_agent   # reuse it together with the same proxy
solution.text         # image-to-text
solution.raw          # the full JSON object
```

### Get a task

```python
task = client.get_task("0193a5b2-7c41-7e2a-9f3d-5b8c1e6a4d20")
print(task.status, task.cost_usd)   # any status, a failed task does not raise here
```

### Report a solution

Tell the API whether the target site accepted (`"good"`) or rejected (`"incorrect"`) the solution:

```python
client.report_task(task.id, "incorrect")
```

### Balance

```python
balance = client.get_balance()
print(balance.balance_usd, balance.balance_milli_cents)  # "12.50", 1250000 (1 USD = 100000 milli-cents)
```

### Usage

Inclusive UTC date range of at most 90 days, optionally grouped by `day`, `type` or `key`:

```python
from datetime import date

usage = client.get_usage(date(2026, 11, 1), date(2026, 11, 4), group_by="type")
for row in usage.days:
    print(row.type, row.solved, row.failed, row.cost_usd)
```

### Public plans

Sent without the API key:

```python
for plan in client.get_public_plans().plans:
    print(plan.name, plan.kind, plan.final_price_usd)
```

## Captcha types

| Type | Builder | Required parameters | Docs |
|---|---|---|---|
| `recaptcha-v2` | `RecaptchaV2` | `website_url`, `website_key` | [recaptcha-v2](https://solver.uno/en/captcha/recaptcha-v2) |
| `recaptcha-v3` | `RecaptchaV3` | `website_url`, `website_key`, `page_action` | [recaptcha-v3](https://solver.uno/en/captcha/recaptcha-v3) |
| `recaptcha-mobile` (soon) | `RecaptchaMobile` | `app_package_name`, `app_key`, `app_action` | [recaptcha-mobile](https://solver.uno/en/captcha/recaptcha-mobile) |
| `hcaptcha` | `Hcaptcha` | `website_url`, `website_key` | [hcaptcha](https://solver.uno/en/captcha/hcaptcha) |
| `turnstile` | `Turnstile` | `website_url`, `website_key` | [turnstile](https://solver.uno/en/captcha/turnstile) |
| `geetest-v3` | `GeetestV3` | `website_url`, `gt`, `challenge` | [geetest-v3](https://solver.uno/en/captcha/geetest-v3) |
| `geetest-v4` | `GeetestV4` | `website_url`, `captcha_id` | [geetest-v4](https://solver.uno/en/captcha/geetest-v4) |
| `funcaptcha` | `Funcaptcha` | `website_url`, `website_public_key` | [funcaptcha](https://solver.uno/en/captcha/funcaptcha) |
| `datadome` | `Datadome` | `website_url`, `captcha_url`, `proxy`, `user_agent` | [datadome](https://solver.uno/en/captcha/datadome) |
| `cloudflare-challenge` | `CloudflareChallenge` | `website_url`, `proxy`, `user_agent` | [cloudflare-challenge](https://solver.uno/en/captcha/cloudflare-challenge) |
| `aws-waf` | `AwsWaf` | `website_url`, `website_key`, `iv`, `context` | [aws-waf](https://solver.uno/en/captcha/aws-waf) |
| `mtcaptcha` | `Mtcaptcha` | `website_url`, `website_key` | [mtcaptcha](https://solver.uno/en/captcha/mtcaptcha) |
| `akamai` (soon) | `Akamai` | `website_url`, `proxy`, `user_agent` | [akamai](https://solver.uno/en/captcha/akamai) |
| `imperva` (soon) | `Imperva` | `website_url`, `script_url`, `cookies`, `proxy` | [imperva](https://solver.uno/en/captcha/imperva) |
| `kasada` (soon) | `Kasada` | `website_url`, `proxy`, `user_agent` | [kasada](https://solver.uno/en/captcha/kasada) |
| `image-to-text` | `ImageToText` | `body` (Base64, or `ImageToText.from_bytes(...)`) | [image-to-text](https://solver.uno/en/captcha/image-to-text) |

Types marked "soon" answer `TYPE_DISABLED` (403) until they are enabled; the builders are ready for that day.
Optional parameters (`proxy`, `user_agent`, `callback_url`, `is_enterprise`, ...) are keyword arguments of each
builder; unset ones are not sent.

Website pages that are not separate API types:

| Page | Send as |
|---|---|
| [reCAPTCHA Enterprise](https://solver.uno/en/captcha/recaptcha-enterprise) | `RecaptchaV2` or `RecaptchaV3` with `is_enterprise=True` |
| [hCaptcha Enterprise](https://solver.uno/en/captcha/hcaptcha-enterprise) | `Hcaptcha` with `is_enterprise=True` |
| [Cloudflare WAF](https://solver.uno/en/captcha/cloudflare-waf) | `CloudflareChallenge` with `variant="waf"` |
| [Cloudflare Interstitial](https://solver.uno/en/captcha/cloudflare-interstitial) | `CloudflareChallenge` with `variant="interstitial"` |
| [Cloudflare UAM](https://solver.uno/en/captcha/cloudflare-uam) | `CloudflareChallenge` with `variant="uam"` |
| [Cloudflare JS Challenge](https://solver.uno/en/captcha/cloudflare-js-challenge) | `CloudflareChallenge` with `variant="js"` |

## Errors

All exceptions derive from `solveruno.SolverUnoError`. API errors are classified by HTTP status and keep `status`,
`code`, `message`, `request_id`, `docs`, `fields`, `retry_after`, `body` and, for `solve`, `idempotency_key`.

| Exception | When | Codes |
|---|---|---|
| `ConfigurationError` | missing key, bad base URL, bad `wait`, idempotency key or verdict; nothing is sent | |
| `ApiError` | any non-2xx answer (base of the classes below) | |
| `ValidationError` | 400 | `VALIDATION_FAILED` (`fields` says which parameter) |
| `AuthenticationError` | 401 | `KEY_INVALID`, `KEY_REVOKED`, `KEY_EXPIRED` |
| `InsufficientFundsError` | 402 | `BALANCE_INSUFFICIENT`, `BUDGET_EXCEEDED` |
| `PermissionDeniedError` | 403 | `IP_NOT_ALLOWED`, `SCOPE_MISSING`, `TYPE_DISABLED` |
| `NotFoundError` | 404 | `TASK_NOT_FOUND` |
| `RateLimitError` | 429 | `RATE_LIMITED`, `DAILY_LIMIT_REACHED` |
| `ServerError` | 5xx | `INTERNAL_ERROR`, `NO_PROVIDER`, `MAINTENANCE` |
| `TaskFailedError` | `solve` finished with a failed task (not charged); has `task`, `code`, `message` | `TASK_TIMEOUT`, `NO_PROVIDER` |
| `NetworkError` | DNS, connect, TLS, reset or timeout; `timeout` tells which | |

```python
import solveruno

try:
    task = client.solve(Turnstile(website_url=url, website_key=key))
except solveruno.AuthenticationError as err:
    print("the API key was rejected:", err.code)
except solveruno.ValidationError as err:
    for problem in err.fields:
        print(f"{problem.field}: {problem.message}")
except solveruno.InsufficientFundsError:
    print("top up the balance at https://solver.uno")
except solveruno.TaskFailedError as err:
    print("not solved, not charged:", err.code)
except solveruno.NetworkError as err:
    print("network problem, timeout" if err.timeout else "network problem", err.idempotency_key)
```

Error codes are available as constants on `solveruno.ErrorCode`. The API key never appears in an error message or
in `repr(client)`. Every code is explained at https://solver.uno/en/docs/errors.

## Retries and timeouts

- Network errors, 429 `RATE_LIMITED` and 500, 502, 503, 504 are retried up to `max_retries` times (default 3).
  400, 401, 402, 403, 404, a 429 `DAILY_LIMIT_REACHED` (it lasts until midnight UTC) and failed tasks are not.
- The delay is `Retry-After` when the server sends one, otherwise exponential backoff (1, 2, 4, 8, 16 seconds), plus
  random jitter of up to the same amount. A `Retry-After` above 60 seconds is raised at once, with `retry_after` set.
- Each HTTP attempt times out after 130 seconds (`timeout=`), enough for the 120 second server wait.
- `solve` sends the same idempotency key on every attempt, so a retry reattaches to the same task without a second
  charge. The key is on the raised error (`err.idempotency_key`); pass it to a later `solve` to pick the task up again.
- Disable retries with `solveruno.Client(max_retries=0)`.

The client is safe to share across threads and keeps a connection open per thread. For asyncio code, call it with
`await asyncio.to_thread(client.solve, task)`. `HTTPS_PROXY` / `NO_PROXY` are honoured.

## Links

- Website: https://solver.uno
- Documentation: https://solver.uno/en/docs
- API reference: https://solver.uno/en/docs/api
- OpenAPI: https://solver.uno/openapi.json
- Errors: https://solver.uno/en/docs/errors
- llms.txt: https://solver.uno/llms.txt
- llms-full.txt: https://solver.uno/llms-full.txt
- agents.md: https://solver.uno/agents.md
- Telegram: https://t.me/solveruno
- Pricing: https://solver.uno/en/pricing

## License

[MIT](LICENSE)
