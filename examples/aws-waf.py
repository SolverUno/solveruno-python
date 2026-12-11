"""Solve AWS WAF with solver.uno.

    export SOLVER_UNO_KEY=uno_test_...   # a sandbox key is free
    python examples/aws-waf.py

Docs: https://solver.uno/en/captcha/aws-waf
"""

import json
import os
import sys

import solveruno
from solveruno.tasks import AwsWaf

if not os.environ.get("SOLVER_UNO_KEY", "").strip():
    sys.exit("Set SOLVER_UNO_KEY first, for example: export SOLVER_UNO_KEY=uno_test_...")

task = AwsWaf(
    website_url="https://example.com/login",
    website_key="AQIDAHjcYuXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
    iv="CgAFRjIwXXXXXXXX",
    context="zPT0jOl1XXXXXXXXXXXXXXXXXXXXXXXX",
)

try:
    result = solveruno.Client().solve(task)
except solveruno.SolverUnoError as err:
    sys.exit(f"solve failed: {err}")

print(f"task {result.id} is {result.status}")
print(json.dumps(result.solution.raw if result.solution else {}, indent=2))
