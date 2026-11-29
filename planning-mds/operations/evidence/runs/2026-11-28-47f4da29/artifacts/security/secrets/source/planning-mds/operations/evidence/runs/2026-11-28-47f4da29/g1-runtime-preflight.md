# G1 Runtime Preflight — F0021

- Role: DevOps
- Reviewer: Claude (Sonnet 5.5) / DevOps
- Date: 2026-11-28
- Run: `2026-11-28-47f4da29`
- Verdict: PASS. Engine, node, PostgreSQL 18 and authentik 2026.2.0 are ready; the first attempt was blocked until Docker Desktop was started.

Result: PASS

## Runtime

The [run-local compose definition](artifacts/runtime/compose.yaml) starts `engine-validation` (cached `brain-f0011-contract-engine` image) and `node-validation` (`node:22`) on the existing `nebula-insurance-brain_default` network; both healthy ([compose-up.txt](artifacts/runtime/compose-up.txt)). The engine venv is `/tmp/f0021-engine-venv` ([uv-sync.txt](artifacts/runtime/uv-sync.txt)).

`brain-postgres` (`brain-postgres:18-pgvector-age`, healthy) hosts a dedicated database `brain_f0021` with `btree_gist` ([create-db.txt](artifacts/runtime/create-db.txt)). Alembic took it from empty to **0017 (head)** ([alembic-upgrade-0017.txt](artifacts/runtime/alembic-upgrade-0017.txt)); migration 0018 will follow 0017. No new credential is introduced.

authentik 2026.2.0 (`brain-authentik-server`, healthy) was started from the repository compose file with throwaway, uncommitted `AUTHENTIK_SECRET_KEY` and bootstrap password values ([authentik-up.txt](artifacts/runtime/authentik-up.txt)).

## Baseline (before any F0021 code change)

| Check | Result | Artifact |
|---|---|---|
| Engine suite (`pytest -c engine/pyproject.toml engine`, `brain_f0021`) | 1878 passed, 3 failed, 5 skipped | [g1-baseline-engine.txt](artifacts/test-results/g1-baseline-engine.txt) |
| Experience Vitest (host, node 24, pnpm 12) | 3 files, 12 tests passed | [g1-baseline-experience.txt](artifacts/test-results/g1-baseline-experience.txt) |

The 3 failures are the same pre-existing environmental ones F0012 recorded (`test_content_restore_v2.py` x2, `test_job_event_reason_migration.py::test_backup_and_isolated_restore…`): `pg_dump`/`pg_restore` are absent from the cached engine image. They cover code F0021 does not modify and are not counted as F0021 regressions or passes.

## Checks deferred from G0

| Check | Result |
|---|---|
| Firefox and Chromium accept, store and send a `__Host-` `Secure; HttpOnly; SameSite=Lax` cookie on `http://localhost` | **Confirmed**: Firefox 132.0 and Chromium 151.0.7922.34 both stored it (`secure=true`) and returned it on the next request ([firefox-chromium-secure-cookie.txt](artifacts/runtime/firefox-chromium-secure-cookie.txt), [script](artifacts/runtime/secure-cookie-check.mjs)). The HTTPS profile fallback is not needed. |
| R3: authentik 2026.2 end-session facts | **Partly verified**, from live discovery and the API schema. Discovery has `end_session_endpoint` (`/application/o/brain/end-session/`) and `revocation_endpoint` (`/application/o/revoke/`). The OAuth2 provider has **no** `post_logout_redirect_uris` field: its fields are `redirect_uris` (list of `{matching_mode, url}`), `logout_uri`, `logout_method`, `invalidation_flow`, `refresh_token_threshold`. The dev blueprint uses invalidation flow slug `default-provider-invalidation-flow`, not the plan's `default-invalidation-flow`. **Still open:** whether authentik redirects back to `post_logout_redirect_uri` with `state`, and which `redirect_uris` entry authorizes it. This needs the confidential client from Step 2 and is a prerequisite for Step 6 (S0005). |

## Readiness for G2

- PostgreSQL is reachable from the engine container; migration 0018 will be proven with upgrade and refused downgrade.
- authentik discovery is served at `http://localhost:9010/application/o/brain/`.
- Playwright 1.49.1 is installed in the scratchpad only; Firefox (1466) and Chromium (1234) exist in `~/.cache/ms-playwright`. The shipped e2e suite must pin its own `@playwright/test` version and browsers.
- Runtime failure triage rule: on any connection-type failure, stop code edits, re-run this preflight, then repeat the unchanged command.
