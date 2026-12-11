"""Solve Imperva / Incapsula (shown as soon on the website) with solver.uno.

    export SOLVER_UNO_KEY=uno_test_...   # a sandbox key is free
    python examples/imperva.py

Docs: https://solver.uno/en/captcha/imperva
"""

import json
import os
import sys

import solveruno
from solveruno.tasks import Imperva

if not os.environ.get("SOLVER_UNO_KEY", "").strip():
    sys.exit("Set SOLVER_UNO_KEY first, for example: export SOLVER_UNO_KEY=uno_test_...")

task = Imperva(
    website_url="https://example.com/login",
    script_url="https://example.com/_Incapsula_Resource?SWJIYLWA=XXXXXXXXXXXXXXXX",
    cookies="visid_incap_XXXXXXX=XXXXXXXX; incap_ses_XXX_XXXXXXX=XXXXXXXX",
    proxy="http://user:pass@203.0.113.10:8080",
)

try:
    result = solveruno.Client().solve(task)
except solveruno.SolverUnoError as err:
    sys.exit(f"solve failed: {err}")

print(f"task {result.id} is {result.status}")
print(json.dumps(result.solution.raw if result.solution else {}, indent=2))
