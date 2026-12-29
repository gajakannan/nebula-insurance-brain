"""F0018 G2: changed executable-line coverage against the run base.

Counts every line added or changed in non-test, non-generated product Python under
engine/ and neuron/ (a new file counts whole). The input is one combined coverage.py JSON
of the full engine and neuron suites. Files nobody measured count as uncovered.

    python3 compute-changed-coverage.py <coverage.json> <out.json>
"""

import ast
import json
import re
import subprocess
import sys

BASE = "e85b165"
SKIP = ("/tests/", "generated", "brain_testing", "benchmarks")
MIGRATION = "/migrations/"
files = json.load(open(sys.argv[1]))["files"]


def git(*arguments):
    return subprocess.run(["git", *arguments], capture_output=True, text=True, check=True).stdout


def changed():
    found, current = {}, None
    for line in git("diff", "-U0", BASE, "--", "engine", "neuron").splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@") and current:
            start, count = re.search(r"\+(\d+)(?:,(\d+))?", line).groups()
            found.setdefault(current, set()).update(
                range(int(start), int(start) + int(count or 1))
            )
    for path in git("ls-files", "--others", "--exclude-standard", "engine", "neuron").split():
        found[path] = set(range(1, 100000))
    return found


rows, totals = [], {"product": [0, 0], "migrations": [0, 0]}
for path, lines in sorted(changed().items()):
    if not path.endswith(".py") or any(part in path for part in SKIP):
        continue
    data = next((d for name, d in files.items() if name.endswith(path)), None)
    if data is None:
        statements = {n.lineno for n in ast.walk(ast.parse(open(path).read())) if isinstance(n, ast.stmt)}
        executed = set()
    else:
        executed = set(data["executed_lines"])
        statements = executed | set(data["missing_lines"])
    relevant = lines & statements
    covered = relevant & executed
    group = totals["migrations" if MIGRATION in path else "product"]
    group[0] += len(covered)
    group[1] += len(relevant)
    if relevant:
        rows.append(
            {
                "file": path,
                "covered": len(covered),
                "changed_statements": len(relevant),
                "percent": round(100 * len(covered) / len(relevant), 1),
                "measured": data is not None,
                "missing": sorted(relevant - executed),
            }
        )
result = {
    "base": BASE,
    **{
        name: {"covered": c, "changed_statements": n, "percent": round(100 * c / max(n, 1), 1)}
        for name, (c, n) in totals.items()
    },
    "files": rows,
}
open(sys.argv[2], "w").write(json.dumps(result, indent=2) + "\n")
print(json.dumps({k: v for k, v in result.items() if k != "files"}, indent=2))
for row in sorted(rows, key=lambda r: r["percent"]):
    print(f"{row['percent']:6} {row['covered']:4}/{row['changed_statements']:<4} {row['file']}")
