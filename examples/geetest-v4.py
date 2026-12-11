"""Solve GeeTest v4 with solver.uno.

    export SOLVER_UNO_KEY=uno_test_...   # a sandbox key is free
    python examples/geetest-v4.py

Docs: https://solver.uno/en/captcha/geetest-v4
"""

import json
import os
import sys

import solveruno
from solveruno.tasks import GeetestV4

if not os.environ.get("SOLVER_UNO_KEY", "").strip():
    sys.exit("Set SOLVER_UNO_KEY first, for example: export SOLVER_UNO_KEY=uno_test_...")

task = GeetestV4(
    website_url="https://example.com/login",
    captcha_id="e392e1d7fd421dc63325744d5a2b9c73",
)

try:
    result = solveruno.Client().solve(task)
except solveruno.SolverUnoError as err:
    sys.exit(f"solve failed: {err}")

print(f"task {result.id} is {result.status}")
print(json.dumps(result.solution.raw if result.solution else {}, indent=2))
