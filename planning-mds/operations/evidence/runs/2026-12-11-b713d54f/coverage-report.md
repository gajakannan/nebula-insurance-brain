# F0013 Coverage Report

Owner: Codex / Quality Engineer. Date: 2026-12-12. Verdict: PASS.

## Coverage Target And Actual Per Layer

The required floor is read from the active contract's coverage_min_pct by the reproducible calculation; it is not duplicated as a separate product policy.

| Scope | Executed changed statements | Changed executable statements | Actual |
|---|---:|---:|---:|
| Authored Python | 388 | 404 | 96.04% |
| Generated Python models | 375 | 375 | 100.00% |
| All changed executable Python | 763 | 779 | 97.95% |

## Raw Artifact Paths

- artifacts/coverage/changed-lines-final.json — per-file changed statements, missed lines, source paths and policy-derived floor.
- artifacts/coverage/engine-with-restore-final.json and .xml — full engine plus unchanged runtime restoration retries.
- artifacts/coverage/examples.json and .xml — example tests and CLI validations.
- artifacts/coverage/compute-changed-coverage.py — calculation retained for review/reproduction.

## Feature-Scoped Notes

The baseline is 9cf9de4f817e4d1bdc415dae4f341492314fcfc0 and head is WORKTREE. Git added-line spans are intersected with coverage.py executable statements; new authored source files use all their measured statements. Tests, data and Markdown are excluded from executable-code denominators; generated Python is reported separately and also included in the all-code total. Executed-line sets are unioned across the recorded engine/example runs. No changed source file is unmeasured. Frontend changes are generated JSON/OpenAPI data with no added executable frontend statements; AJV and frontend regressions are recorded separately.

## Waiver Block

None. Both authored and all-code totals meet the active contract floor.

## Result

PASS.
