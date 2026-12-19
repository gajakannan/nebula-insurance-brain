"""F0014 G2: changed executable-line coverage vs the run base (4a00a45).

Counts lines added or modified in non-test, non-migration, non-generated Python
under engine/ and neuron/ (new files count every statement) against coverage.py
JSON reports from the containers (paths are matched by their src-relative suffix).
"""
import json, re, subprocess, sys

BASE = "4a00a45"
reports = [json.load(open(p))["files"] for p in sys.argv[1:-1]]
out = sys.argv[-1]


def changed(root):
    diff = subprocess.run(["git", "diff", "-U0", BASE, "--", root], capture_output=True, text=True).stdout
    found, cur = {}, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@") and cur:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            s, n = int(m.group(1)), int(m.group(2) or 1)
            found.setdefault(cur, set()).update(range(s, s + n))
    for f in subprocess.run(["git", "ls-files", "--others", "--exclude-standard", root], capture_output=True, text=True).stdout.split():
        found[f] = set(range(1, 100000))
    return found


rows, tot, hit = [], 0, 0
for root in ("engine", "neuron"):
    for f, lines in sorted(changed(root).items()):
        if not f.endswith(".py") or "/tests/" in f or "/migrations/" in f or "generated" in f or "brain_testing" in f or "benchmarks" in f:
            continue
        suffix = f.split("/src/")[-1]
        data = next((r[k] for r in reports for k in r if k.endswith(suffix)), None)
        if data is None:
            rows.append({"file": f, "status": "not measured"})
            continue
        ex, miss = set(data["executed_lines"]), set(data["missing_lines"])
        c = lines & (ex | miss)
        h = len(c & ex)
        tot, hit = tot + len(c), hit + h
        rows.append({"file": f, "covered": h, "changed_statements": len(c)})
result = {"base": BASE, "covered": hit, "changed_statements": tot, "percent": round(100 * hit / max(tot, 1), 1), "files": rows}
open(out, "w").write(json.dumps(result, indent=2) + "\n")
print(json.dumps({k: v for k, v in result.items() if k != "files"}))
