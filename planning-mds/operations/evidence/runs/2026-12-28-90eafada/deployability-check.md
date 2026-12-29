# Deployability Check — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Reviewer: Claude / DevOps
- Date: 2026-12-29
- Result: PASS WITH RECOMMENDATIONS

## Runtime changes

| Change | Effect | Evidence |
|---|---|---|
| Migration 0021 (21 additive tables) | No existing row is changed | `test_f0018_migration.py` |
| Migration 0022 (roles, row security, guard functions) | Checks owners, tables and roles first and refuses an unknown state. The downgrade refuses once isolation is in use | `test_f0018_migration.py` |
| Two logins per process, no default database URL | A missing, wrong, swapped or privileged login stops the process at start | `test_f0018_process_configuration.py`, `test_f0018_runtime_roles.py` |
| New worker process `brain_worker.outbox_projector` | Delivers outbox events | same |
| New package `brain-commits`; lock changes are additions only | No new third-party dependency | `engine/uv.lock`, `neuron/uv.lock` |
| End-to-end stack | Migration and seeding run in one-off containers; the API gets only its two logins | browser suite, 28 passed |
| Backup and restore | Roles, owners and rights are restored; scope tickets are not | `artifacts/g2-restore-drill.txt` |
| CI | Migration login, local logins, F0018 suites, worker scope suite | `.github/workflows/ci-gates.yml` |

Operating steps: `docker/runtime-roles-runbook.md` (order of migration, passwords, issuer binding, cutover, rollback) and `docker/content-integrity-runbook.md`.

## Cutover order

1. Stop the writers and take a backup. 2. Migrate to 0022 as `brain_migrator` or an administrator. 3. Give the logins their passwords from the secret store. 4. Bind the worker's and the release operator's principals. 5. Start the processes with their new URLs. Security passed the finished 0022 for the exact file hashes in `security-review-report.md`, under the five conditions there.

The shared Compose database of this workstation was not migrated; it stays at 0019.

## Runtime-blocked events

- The three tests that call `docker` ran on the host.
- Port 9010 belongs to the developer's running identity provider. The browser suite therefore ran on a private container network without published ports.
- The first browser rerun on the final code failed on the identity provider start-up; see `test-execution-report.md`.
- The first Python dependency audit and the first contract run failed on container start options and were repeated.

## Recommendations

Non-blocking; each is deferred with an owner and follow-up and needs the PM Acceptance Line in `pm-closeout.md`.

- [medium] OPS-F18-01 a worker scope carries no delegation, so a delegated document job would be denied; no shipped submitter creates one — owner: Architect; follow-up: the first feature that submits delegated jobs; non-blocking
- [medium] DEP-F18-01 raise pypdf to >=7.2.0 (CVE-2026-150312, memory use from a crafted cmap; reachable in the resource-limited converter process) and litellm, transformers, pillow when fixed (not reachable) — owner: AI Engineer; follow-up: dependency change before the next conversion feature; non-blocking
- [low] DEP-F18-02 raise parse5 and semver in `experience/` (development and test tools only; not in the shipped bundle) — owner: Frontend Developer; follow-up: next `experience/` change; non-blocking
