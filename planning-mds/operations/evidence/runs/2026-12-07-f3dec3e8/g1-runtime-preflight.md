# G1 — Runtime preflight

Role: DevOps. Reviewer: Codex. Date: 2026-12-07.
Result: PASS

Existing project runtime container brain-f0021-47f4da29-engine-validation-1 is healthy, built from docker/contracts/Dockerfile using Python 3.14.4 and /opt/venvs/engine. Product is bind mounted at /app/brain; imported brain_persistence resolves to that live source. brain-postgres is healthy, PostgreSQL 18.6; psycopg connectivity succeeds. Its shared development brain database starts at migration 0015. Tests use BRAIN_MIGRATION_ADMIN_URL=postgresql://brain:brain@brain-postgres:5432/postgres and owned disposable databases; shared development DB is backed up before applying existing migrations through 0019. Missing pg_isready in validation image is not a database failure; psycopg query is the readiness probe.

Docker images, containers, source import path and SQL server version were inspected before test execution. No new dependencies or deployable added. Commands from this point are logged with output artifacts.

## Final workspace runtime recovery

The initial build-only /opt interpreter could generate contracts but lacked later provenance/ontology workspace packages for the full suite. Editable source imports and PostgreSQL 0019 were verified in the existing /tmp/f0021-engine-venv; unchanged engine tests reran there. Host-only Docker restore drills ran on the locked host venv as their test source documents. Missing btree_gist in the newly created isolated DB was restored with the required extensions before migration, without code changes. Full details and retained failures are in test-execution-report.md.
