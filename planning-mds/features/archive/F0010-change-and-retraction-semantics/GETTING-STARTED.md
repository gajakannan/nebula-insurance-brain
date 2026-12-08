# F0010 — Getting Started

F0010 shipped in run `2026-11-30-119eb5ab` and was archived on 2026-11-30. Audit `2026-12-07-bd6422fb` found delivery and closeout gaps; remediation `2026-12-07-f3dec3e8` is implemented, verified and operator approved. See [STATUS](STATUS.md) for current review/approval state. ADR-0083 was explicitly accepted by the operator on 2026-12-07.

## Delivered entry points

- `brain_temporal.commit.CanonicalCommitService.commit`: governed change reasons, reviewed correction/retraction, immutable predecessor history and atomic commit/audit/outbox.
- `brain_provenance.change_history.ChangeHistoryReader.read`: internal authorized history; HTTP exposure remains F0020. The reader emits `change-history-result/v2`; released v1 remains available unchanged. Actor attribution comes from the original commit's durable authorization audit, never the current reader. Missing legacy attribution is explicit and incomplete.
- `brain_contracts.lifecycle.validate_event`: lifecycle payload schema and substitution validation. Pure enums and rejection codes live in `brain_domain.lifecycle`; the domain imports no contracts runtime.
- Migration `0019_f0010_change_reason_check.py`: additive reason CHECK only. No new migration is added by remediation.

## Runtime verification

Use the pinned project validation image from `docker/contracts/Dockerfile` and the healthy PostgreSQL service. Do not run owned-database suites without `BRAIN_MIGRATION_ADMIN_URL`: absence skips the PostgreSQL proof. From the product root:

```bash
docker build -f docker/contracts/Dockerfile --target engine-validation -t brain-f0010-engine:remediation .
docker run --rm --network container:brain-postgres -v "$PWD:/app/brain" -w /app/brain -e BRAIN_MIGRATION_ADMIN_URL=postgresql://brain:brain@localhost:5432/postgres brain-f0010-engine:remediation /opt/venvs/engine/bin/python -m pytest engine/tests/integration/test_f0010_retraction.py engine/tests/integration/test_f0010_eternal.py engine/tests/integration/test_f0010_change_history.py engine/tests/integration/test_f0010_migration.py engine/tests/integration/test_f0010_review_linkage.py -q
```

The fixture creates uniquely named disposable databases, migrates each to head and removes them afterward. Never point fixture cleanup at a populated application database. Complete executed commands, environment and results are recorded in the remediation evidence package, alongside contract, regression, coverage and review reports. CI selects all F0010 PostgreSQL suites, including the review-linkage regression explicitly.

## Local development database

The former 0015 database was backed up with `pg_dump -Fc` inside `brain-postgres` at `/tmp/f0010-before-remediation-2026-12-07.dump` and upgraded through existing migrations to 0019 during remediation. No database dump is committed. See `artifacts/dev-database-upgrade.txt` in the remediation run for applied revisions. Shared development security tests must use a database at head; owned integration suites remain isolated.

## Boundaries and handoffs

- F0018: review-to-commit orchestration, source authority, RLS and recording withdrawal/revocation/deletion; its README carries the F0010 receiving obligations.
- F0020: HTTP history/retraction routes. F0022/F0023: UI. F0026: deletion/restore proof. F0056: derived invalidation. F0027: merges.
- `split` is server assigned; end revisions are not successions; reserved reasons stay inactive.
- ADR-0078 D8's amendment is implemented under ADR-0083, Accepted 2026-12-07. ADR-0043 stays Proposed until F0026.

Inspect the completed remediation through the sibling framework using its product-pinned revision and run `2026-12-07-f3dec3e8`; no planning or implementation task remains to resume. Read the archived assembly plan, this run's action-context and gate decisions first.
