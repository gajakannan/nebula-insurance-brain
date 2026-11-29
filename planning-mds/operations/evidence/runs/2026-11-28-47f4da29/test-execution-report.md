# F0021 Test Execution Report

- Role: Quality Engineer
- Reviewer: Claude (Sonnet 5.5) / Quality Engineer
- Date: 2026-11-28
- Run: `2026-11-28-47f4da29`
- Verdict: PASS

Result: PASS

## Results

| Suite | Command (container) | Result | Evidence |
|---|---|---|---|
| Engine, full suite on PostgreSQL | `pytest` in `brain-f0021-47f4da29-engine-validation-1` | 2123 passed, 5 skipped, 3 failed | `artifacts/test-results/g2-final-engine.txt` |
| Engine lint/type | `ruff check`, `ruff format --check`, `mypy` (CI scope plus `brain-ontology`) | clean | same file |
| Contract suites | `generate.py --check`, `scripts/contracts/tests`, `brain-contracts` tests | 583 passed; bundle digest `8bb06a28…`, 119 artifacts | run README, Step 6 |
| Shell unit/component | `pnpm exec vitest run --coverage` (node-validation image, host mirror) | 60 passed (8 files) | `artifacts/test-results/g2-final-experience.txt` |
| Shell lint/type/build | `eslint .`, `tsc -b`, `vite build` | clean (0 errors); initial JS 167,356 bytes gzip vs 180,000 budget | same file |
| Real browser, Chromium and Firefox | `scripts/e2e/run.sh` from clean volumes | **28 of 28 passed** (14 specs × 2 projects) | `artifacts/e2e/` (`playwright-report.json`, `run-summary.txt`, `versions.txt`) |

Browser and stack versions: Playwright 1.65.1 (Chromium 159, Firefox 1572 builds), authentik 2026.2.0, PostgreSQL 18 with pgvector/AGE, Python 3.14.4, Node 22/24.

## The three engine failures are the baseline

`test_dump_and_isolated_restore_preserve_bytes_indexes_and_date_lineage[1]`, `[2]` and `test_backup_and_isolated_restore_preserve_reason_column_and_rows` need `pg_dump`/`pg_restore`, which the validation image lacks. They failed identically at G1 before any F0021 code (the G1 baseline files in `artifacts/test-results/`). No other failure remains.

## Defects found by the tests during the run (all fixed and re-tested)

| Defect | Found by | Fix |
|---|---|---|
| Event written on a second connection while the row lock is held deadlocks | `test_bff_logout_session` (logout of an expired session) | `LockedSession.record_event` |
| Engine verified access tokens against the public IdP address | e2e (container cannot reach `localhost:9010`) | signing keys fetched through the back-channel base URL |
| `FlagGate` selector returned a new object once the session was cleared (render loop) | shell component tests | frozen empty default |
| Stale `pending` sign-out record left the shell on "Loading" | e2e `logout` | redirect before the router exists |
| A closed popup was declared failed before its late signal arrived; the focus poll aborted the re-authentication read | e2e Firefox | 2 s grace, poll stands aside while a popup is pending, one re-read on abort |
| Redirect routes undocumented in OpenAPI; two route-enumeration tests assumed six routes | engine route tests | `status_code=302` on the redirect routes; tests updated |
| Recorder could not read compressed IdP bodies | e2e (rotation proof, end-session strip) | `accept-encoding: identity` on the back-channel |

## Observed IdP behaviour recorded

- authentik 2026.2.0 rotates the refresh token on every refresh grant; the token revoked at logout is the rotated one (AC2 proof).
- authentik 2026.2.0 ignores `post_logout_redirect_uri` and `state`; the custom invalidation flow returns the browser (R3, Option A).

## Acceptance criteria

All 55 ACs are covered by at least one passing test (map in `test-plan.md`). S0009 AC1–AC5 pass in both browsers. Residual (accepted in ADR-0082 D7): `end_session = completed` records that the browser returned within two minutes, not authentik's confirmation.

## Frontend notes (feature level)

- The shell is feature-complete for S0003 AC6, S0004, S0005 AC5/AC6, S0006 and S0007: 60 component and unit tests cover the API client, the four hygiene triggers, popup re-authentication, the blocked-request queue, the idle warning, the route seam (flag off or unknown, lazy load, failed import) and the signed-out page.
- Accessibility: axe (WCAG 2.0/2.1/2.2 A and AA tags) reports no serious or critical violation on Home, the review route, not-found, sign-in-failed, too-many-attempts and signed-out at 1280 px and 360 px, in both browsers.
- Lint rules forbid `localStorage`, `sessionStorage` (outside the sign-out record), `indexedDB`, `caches`, an `Authorization` literal and any `fetch` outside `apiClient`.
