# Coverage Report — F0014 Document Profile model

- Run: `2026-12-18-bfac554b`
- Reviewer: Claude / Quality Engineer
- Date: 2026-12-19
- Result: PASS WITH RECOMMENDATIONS

## Method

Changed executable lines are measured against base `4a00a45` with `artifacts/coverage/compute-changed-coverage.py`. A line counts when it was added or modified in non-test, non-migration, non-generated Python under `engine/` and `neuron/`; every statement of a new file counts. The inputs are coverage.py JSON from the final container runs: `artifacts/coverage/engine-full-final2.json` (engine full suite) and `artifacts/coverage/neuron-full-final.json` (neuron full suite). The result is `artifacts/coverage/changed-lines.json`.

## Result

| Scope | Covered / changed statements | % |
|---|---|---|
| All changed executable code | 1466 / 1580 | **92.8** |
| `brain_documents` (new package) | 638 / 684 | 93.3 |
| `brain_ontology` (profiles, compiler, impact, cli) | 319 / 327 | 97.6 |
| Engine API/worker/jobs/persistence seams | 212 / 219 | 96.8 |
| Neuron `brain_ingestion` (submission, worker, content workflow, CLI) | 297 / 350 | 84.9 |

The floor is the contract's `coverage_min_pct`. The F0014 total and every listed scope are above it. CI adds an 80% `brain_documents` gate over the F0014 PostgreSQL suites.

## Gaps

- `worker_cli.py`: 35/70 (the package command branches in `main()`; QE-F14-01).
- `scripts/validation/f0014_profile_cases.py` and `scripts/ops/verify_content.py` run out of process. They are proved by the case receipt and the host restore suites, not measured.

## Recommendations

Non-blocking; each is deferred with an owner and follow-up and needs the PM Acceptance Line in `pm-closeout.md`.

- [low] QE-F14-01 CLI-level cases for the package commands in worker_cli main — owner: Quality Engineer; follow-up: next F0014-touching change or F0026; non-blocking
