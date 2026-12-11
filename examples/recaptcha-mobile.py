"""Solve reCAPTCHA Mobile (shown as soon on the website) with solver.uno.

    export SOLVER_UNO_KEY=uno_test_...   # a sandbox key is free
    python examples/recaptcha-mobile.py

Docs: https://solver.uno/en/captcha/recaptcha-mobile
"""

import json
import os
import sys

import solveruno
from solveruno.tasks import RecaptchaMobile

if not os.environ.get("SOLVER_UNO_KEY", "").strip():
    sys.exit("Set SOLVER_UNO_KEY first, for example: export SOLVER_UNO_KEY=uno_test_...")

task = RecaptchaMobile(
    app_package_name="com.example.app",
    app_key="6LcXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
    app_action="login",
)

try:
    result = solveruno.Client().solve(task)
except solveruno.SolverUnoError as err:
    sys.exit(f"solve failed: {err}")

print(f"task {result.id} is {result.status}")
print(json.dumps(result.solution.raw if result.solution else {}, indent=2))
