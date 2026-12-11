"""Quick start: solve a Turnstile widget with a free sandbox key and print the token.

    export SOLVER_UNO_KEY=uno_test_...
    python examples/quickstart.py
"""

import os
import sys

import solveruno
from solveruno.tasks import Turnstile

if not os.environ.get("SOLVER_UNO_KEY", "").strip():
    sys.exit("Set SOLVER_UNO_KEY first, for example: export SOLVER_UNO_KEY=uno_test_...")

client = solveruno.Client()  # reads SOLVER_UNO_KEY
try:
    task = client.solve(
        Turnstile(website_url="https://example.com/login", website_key="0x4AAAAAAAXXXXXXXXXXXXXX")
    )
except solveruno.SolverUnoError as err:
    sys.exit(f"solve failed: {err}")

print(task.solution.token if task.solution else task.status)
