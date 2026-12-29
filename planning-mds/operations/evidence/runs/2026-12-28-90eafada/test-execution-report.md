# Test Execution Report — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Reviewer: Claude / Quality Engineer
- Date: 2026-12-29
- Result: PASS WITH RECOMMENDATIONS

## Results (images built from the worktree in this run)

| Suite | Result | Evidence |
|---|---|---|
| Engine full suite (PostgreSQL, 14 parallel shards) | 2820 passed; 3 failed because they call `docker`, which the image lacks | `artifacts/g2-engine-full-suite.txt` |
| The restore suites that call `docker` | host: 13 passed, including those 3 | `artifacts/g2-engine-restore-host.txt` |
| Neuron full suite (PostgreSQL, Docling) | 317 passed, 35 skipped: 29 need a live model or its endpoint, 6 need cgroup or namespace rights | `artifacts/g2-neuron-full-suite.txt` |
| The 6 resource-limit tests, on the host | file passes completely: 15 passed | `artifacts/g2-neuron-limits-host.txt` |
| Contracts: generate check; 663 cases, 1989 results, 0 mismatches; installation from wheel and source; three ontology releases recompiled | pass; 775 + 99 + 8 tests | `artifacts/g2-contracts.txt`, `artifacts/test-results/conformance.json` |
| Backup and restore drill on a 0022 database | pass; owners, privileges, policies and function rights identical; no scope ticket restored | `artifacts/g2-restore-drill.txt` |
| Browser suite on a private network, API with its runtime logins | 28 passed (14 per browser) | `artifacts/g2-browser-suite.txt` |
| Dynamic probes of the running API | 147 requests over 15 operations, 0 failures | `artifacts/security/dast-probe.txt` |
| Lint and types (ruff, mypy) | pass: engine 186 files, neuron 55 files | — |

Baseline before the first code change: engine 2527 passed, 3 failed (the same three); neuron 303 passed, 35 skipped.

## Frontend (feature-level)

F0018 changes no screen, component or style. Its frontend part is the regenerated contract delivery in `experience/src/generated/contracts/v1`. TypeScript build, eslint, 60 unit tests and the production build pass, and AJV accepts and rejects the same 663 cases as Python. The browser suite was run because sign-in, session, refresh and logout now use the new database logins. UX and theme checks do not apply.

## Defects found by these runs and fixed

| Found by | Defect | Fix |
|---|---|---|
| Dynamic probe | `GET /packages/{id}` returned 500 for the real API login: it read the package before a knowledge base was open | Scope issue by package (R43) |
| HTTP suites as `brain_app` | A competing review decision returned 500: an F0009 trigger reads `audit_event` | The trigger runs as the guard owner (R45) |
| Ontology suites as `brain_ontology` | The refused extension command failed on an unlisted audit event | Event added to the closed list (R46) |
| Coverage gaps | `read_attempt` could not work under row security | It takes the slot (R38) |
| Coverage gaps | A replaced referral task had no review batch, so nobody could decide it | Own batch (R44) |
| Code and Security review (G3) | An answer could contradict its cited source: directly, through a derivation block, through ending evidence, or as a missing or negative answer against a silent or unreadable source | Support rule and empty rule register (R47, R54, R55) |
| Code review (G3) | A failing resend could record a refusal for a landed commit; a commit could rest on a deleted assertion | R48, R49, R56 |
| Security review (G3) | Audit rows could be backdated or carry no scope; foreign members of guard roles were not detected | R53, R57 |
| Restore drill | Restore of a Compose dump failed on extension schemas (older defect) | Restore into an empty database (R41) |

The first three defects were invisible while those suites connected as administrator. The HTTP suites, the process start-up tests and the PostgreSQL worker suites now use the real logins. Some helper-level tests, the synthetic seeding helpers and the SQLite queue tests still do not, so they prove logic, not database rights. A test compares every trigger with the rights of its writers.

## Failed attempts

| Attempt | Cause | Outcome |
|---|---|---|
| Browser suite rerun on the final code: 4 of the first 4 tests timed out, then stopped | The private identity provider failed to apply its development blueprint during first start, so sign-in answered 404. An environment race, not a product fault | The runner now waits for the blueprint and applies it again when it failed |
| Second rerun: no tests ran | Leftover files of the stopped run belonged to root | Cleaned; the third run passed 28 of 28 |
| Earlier engine runs with real logins | The defects listed above | Fixed; full suites repeated |

## Measurements (S0010 AC6)

Development host, one client, real logins. These are observations, not a service target.

| Case | Samples | Median ms | p95 ms | Statements |
|---|---|---|---|---|
| commit | 40 | 124.8 | 148.0 | 104 |
| replay of the same request | 40 | 74.6 | 98.5 | 54 |
| stale version conflict | 40 | 134.8 | 160.0 | 127 |
| refused without a capability | 40 | 47.1 | 53.9 | 22 |
| read the fact | 40 | 40.9 | 63.7 | 22 |

Delivery: 122 events in 1.34 s (90.9 per second), 0 undelivered. Raw data: `artifacts/test-results/commit-measurements.json`.

## Acceptance criteria

All 70 criteria have an observed proof on the final code (`test-plan.md`). The first G2 report claimed the same and was wrong. Independent review at G3 showed that a fact could contradict the source it cites (S0001 AC2, S0002 AC4, S0010 AC2) and that a deletion did not wait for a running commit or bind a later one (S0008 AC5). These were fixed (R47–R57), tested, and all suites above were run again on the corrected code. S0007 is proved with a synthetic rule only: F0018 registers no derivation rule, so the API refuses every submitted derivation until F0065 registers one.

## Recommendations

Non-blocking; each is deferred with an owner and follow-up and needs the PM Acceptance Line in `pm-closeout.md`.

- [low] QE-F18-01 CLI-level cases for the package and enqueue-refusal branches of `worker_cli` — owner: Quality Engineer; follow-up: next worker CLI change (continues QE-F14-01); non-blocking
- [low] API-F18-01 one request reaches one knowledge base; a mixed review batch ends in 404 — owner: Backend Developer; follow-up: F0022 review screens; non-blocking
- [low] OPS-F18-02 agree a latency target for commits (p95 about 150 ms and 104 statements on a development host) — owner: Architect; follow-up: F0026 qualification; non-blocking
