"""Solve hCaptcha with solver.uno.

    export SOLVER_UNO_KEY=uno_test_...   # a sandbox key is free
    python examples/hcaptcha.py

Docs: https://solver.uno/en/captcha/hcaptcha
"""

import json
import os
import sys

import solveruno
from solveruno.tasks import Hcaptcha

if not os.environ.get("SOLVER_UNO_KEY", "").strip():
    sys.exit("Set SOLVER_UNO_KEY first, for example: export SOLVER_UNO_KEY=uno_test_...")

task = Hcaptcha(
    website_url="https://example.com/login",
    website_key="00000000-0000-0000-0000-000000000000",
)

try:
    result = solveruno.Client().solve(task)
except solveruno.SolverUnoError as err:
    sys.exit(f"solve failed: {err}")

print(f"task {result.id} is {result.status}")
print(json.dumps(result.solution.raw if result.solution else {}, indent=2))
