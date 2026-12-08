# F0010 remediation deployability

Role: DevOps. Reviewer: Codex. Date: 2026-12-07.
Result: PASS

## Runtime / Deployment Config Changes

Only `.github/workflows/ci-gates.yml` changes deployment/CI behavior: the owned-PostgreSQL persistence step selects `engine/tests/integration/test_f0010_*.py`, including all original four files and new historical-review linkage regression. Existing BRAIN_MIGRATION_ADMIN_URL is retained. No new service, port, secret or environment contract ships.

## Migrations / Rollback

No migration file changed. Local brain DB was backed up in brain-postgres to `/tmp/f0010-before-remediation-2026-12-07.dump`, then existing revisions 0016–0019 applied; `artifacts/dev-database-upgrade.txt` records it. Verification returned 0019. The regression runtime used a separate database f0010_remediation_f3dec3e8 with required extensions and head migration. Application code rollback uses the prior revision; released history v1 is unchanged alongside the new v2 resource. Data dumps are kept outside the repository.

## Env / Config Contract

Existing project validation containers are healthy. Contract generation uses its pinned build environment; full workspace tests use `/tmp/f0021-engine-venv` in the same container, whose editable imports resolve to /app/brain. Three Docker-based restore tests explicitly require host Docker and passed there against disposable databases. No dependency or lockfile was changed.

## Runtime Evidence

The service launched temporarily on port 8110 for DAST, returned HTTP 200 for health/OpenAPI and was stopped after scanning. ZAP reports 0 fail/0 warn and 119 passing rules; raw informational notes are triaged in security-review-report.md. Tests, contract/build checks, source type/lint checks and final coverage are documented with exact commands in commands.log. No production rollout, remote CI run for the uncommitted candidate or deployment is claimed.

## Cleanup

Temporary DAST API was stopped; the dedicated f0010_remediation_f3dec3e8 database was dropped after verification. The populated development brain database remains at revision 0019, with its pre-migration backup retained outside the repository.
