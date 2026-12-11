"""Solve a Cloudflare challenge page with solver.uno.

    export SOLVER_UNO_KEY=uno_test_...   # a sandbox key is free
    python examples/cloudflare-challenge.py

Docs: https://solver.uno/en/captcha/cloudflare-challenge
"""

import json
import os
import sys

import solveruno
from solveruno.tasks import CloudflareChallenge

if not os.environ.get("SOLVER_UNO_KEY", "").strip():
    sys.exit("Set SOLVER_UNO_KEY first, for example: export SOLVER_UNO_KEY=uno_test_...")

task = CloudflareChallenge(
    website_url="https://example.com/login",
    proxy="http://user:pass@203.0.113.10:8080",
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
)

try:
    result = solveruno.Client().solve(task)
except solveruno.SolverUnoError as err:
    sys.exit(f"solve failed: {err}")

print(f"task {result.id} is {result.status}")
print(json.dumps(result.solution.raw if result.solution else {}, indent=2))
