"""F0014-S0008 AC1/AC2: run the document-profile and package cases on PostgreSQL.

One documented command (inside the neuron validation runtime with Docling's system
libraries, against a PostgreSQL server where it may create owned databases):

    BRAIN_MIGRATION_ADMIN_URL=postgresql+psycopg://brain:brain@localhost:5432/brain \\
      uv run --no-sync --project neuron python scripts/validation/f0014_profile_cases.py \\
      --output <receipt.json>

Each case set migrates its own database to head, submits every member fresh
through the trusted submitter and drains the worker and importer. The command
exits non-zero when any case fails and names the failing case. It writes a JSON
receipt with every case outcome; it never prints document content.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "neuron/tests/integration/test_f0014_cases.py"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="JSON receipt path")
    args = parser.parse_args(argv)
    if not os.environ.get("BRAIN_MIGRATION_ADMIN_URL"):
        print("BRAIN_MIGRATION_ADMIN_URL is required", file=sys.stderr)
        return 2
    env = {**os.environ, "BRAIN_REQUIRE_POSTGRES": "1"}
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-c", str(ROOT / "neuron/pyproject.toml"), str(CASES),
         "-q", "-rA", "-p", "no:cacheprovider", "-W", "ignore::DeprecationWarning"],
        cwd=ROOT, env=env, capture_output=True, text=True, check=False,
    )
    # The `-rA` short summary names every case: "PASSED path::test" or
    # "FAILED path::test - AssertionError: case: <name>".
    cases = []
    for line in completed.stdout.splitlines():
        found = re.match(r"^(PASSED|FAILED|ERROR|SKIPPED)\s+\S*::(\w+)(?:\s+-\s+(.*))?$", line)
        if not found:
            continue
        status, name, message = found.groups()
        named = (message or "").split("case:", 1)[1].strip() if "case:" in (message or "") else None
        cases.append({"case": name, "status": status.lower(), "failed_case": named})
    receipt = {
        "command": "scripts/validation/f0014_profile_cases.py",
        "status": "pass"
        if completed.returncode == 0 and cases and all(c["status"] == "passed" for c in cases)
        else "fail",
        "exit_code": completed.returncode,
        "cases": cases,
        "synthetic": True,
    }
    text = json.dumps(receipt, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    if receipt["status"] != "pass":
        sys.stderr.write(completed.stdout[-4000:])
    return 0 if receipt["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
