# Coverage Report — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Reviewer: Claude / Quality Engineer
- Date: 2026-12-29
- Result: PASS WITH RECOMMENDATIONS

## Method

Changed executable lines are measured against base `e85b165` with `artifacts/coverage/compute-changed-coverage.py`. It counts every added or changed statement of non-test, non-generated Python under `engine/` and `neuron/`; a new file counts whole. The input combines coverage data of the full engine suite, the full neuron suite, with greenlet tracing for the async database code. Subprocesses and the host restore run are not measured.

## Result

| Scope | Covered / changed statements | % |
|---|---|---|
| All changed product code | 2852 / 2977 | **95.8** |
| Migrations 0021, 0022 and `env.py` | 284 / 286 | 99.3 |
| `brain_api` | 160 / 164 | 97.6 |
| `brain_commits` | 923 / 950 | 97.2 |
| `brain_documents` | 3 / 3 | 100.0 |
| `brain_domain` | 218 / 219 | 99.5 |
| `brain_ingestion` | 63 / 105 | 60.0 |
| `brain_jobs` | 22 / 23 | 95.7 |
| `brain_ontology` | 16 / 16 | 100.0 |
| `brain_persistence` | 1103 / 1140 | 96.8 |
| `brain_security` | 160 / 167 | 95.8 |
| `brain_temporal` | 69 / 71 | 97.2 |
| `brain_worker` | 115 / 119 | 96.6 |

The floor is 80%.

## Gaps

- `worker_cli.py` (29/55) and `document_worker.py` (3/6): package commands, enqueue refusals and the loop with live inference (QE-F18-01).
- `integrity_sweep.py` (31/44): the per-artifact failure counters; the operations behind them are proved in `test_content_migration_states.py`.
- `operator_capabilities.py` (26/33): thin calls that the provisioning script makes in a subprocess, where `test_f0018_operator.py` proves them.

## Recommendations

Non-blocking; each is deferred with an owner and follow-up and needs the PM Acceptance Line in `pm-closeout.md`.

- [low] QE-F18-01 CLI-level cases for the package and enqueue-refusal branches of `worker_cli` — owner: Quality Engineer; follow-up: next worker CLI change (continues QE-F14-01); non-blocking
