# DevOps — F0014 completion audit

Reviewer: Codex / devops, 2026-12-19. Product root `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`; review run `2026-12-19-a3c50660`; selected run `2026-12-18-bfac554b`; HEAD `b8cf066`. RUN_DEVOPS=yes. No repairs performed.

## Decision

Deployability PASS WITH RECOMMENDATIONS: one new medium CI regression gap; zero critical/high DevOps findings.

## Findings by severity

### FR-DEV-01 — medium — New PostgreSQL submission/package cases are never selected with a database in CI

Owner: devops. Evidence: `.github/workflows/ci-gates.yml:215` invokes the generic neuron suite without `BRAIN_MIGRATION_ADMIN_URL`. The new harness `neuron/tests/integration/f0014_support.py:69` reads only that variable and skips at `:73` unless present (or fails only when the independently unset `BRAIN_REQUIRE_POSTGRES=1`). The PostgreSQL runtime-stack neuron steps at `.github/workflows/ci-gates.yml:393` and `:406` explicitly select only `test_document_process_recovery.py`, `test_content_worker_v2.py` and `test_worker_cli_enqueue.py`, using the older `BRAIN_TEST_POSTGRES_URL`. Neither `test_f0014_submission.py` nor `test_f0014_cases.py` is selected there. Thus fresh selection, content-only conversion and package scenario proofs can regress while this workflow stays green.

Impact: missing continuous regression protection for the newly shipped submission/worker/package composition. The locally recorded container proof is real (250 engine and 27 neuron scoped passes), so this is medium rather than an unproved required AC or a release blocker. Rework route: DevOps targeted CI change in the feature lifecycle; select both new neuron integration files in a PostgreSQL-enabled step with `BRAIN_MIGRATION_ADMIN_URL` and `BRAIN_REQUIRE_POSTGRES=1`, then retain a zero-skip result. No target date or operator acceptance is invented by this audit.

## Completion checks / raw evidence

Runtime preflight precedes G2 testing: selected-run `artifacts/g1-postgres-readiness.txt:1` shows healthy PostgreSQL and Authentik containers, PostgreSQL 18.6 and extensions, `SELECT 1`, Alembic 0019. `artifacts/g1-engine-postgres.txt:1` and `artifacts/g1-neuron-postgres.txt:1` show container connectivity. Subsequent F0014 owned databases migrate to head via `neuron/tests/integration/f0014_support.py:83` and the engine test harness; scoped result artifacts show 250 and 27 passes. Full engine's three Docker restore failures have 13 passing host proofs in `artifacts/g2-engine-restore-host.txt:1`.

Migration is additive and retained-history aware: `engine/migrations/versions/0020_f0014_document_profiles.py:234` adds the nullable legacy-compatible run column; `:255` enforces a nonempty package at commit; `:272` installs append-only truncation guards; `:307` checks retained history before downgrade and `:328` refuses populated rollback. Runbook `planning-mds/features/archive/F0014-document-profile-model/GETTING-STARTED.md:9` requires migration before use, and explains changed CLI flags/content-only limitations.

CI new release reproducibility and profile validation are concretely wired at `.github/workflows/ci-gates.yml:50`; host minimum Python check at `:158`; `brain_documents` mypy at `:155` and PostgreSQL coverage gate at `:320` enforce 80%. No new service/port/env/secret is introduced by F0014's CI diff or runbook. Changes add the workspace package and locked dependencies. Prior feature evidence records images built and rerun after locks changed; this audit does not claim to rebuild/deploy images itself.

Docling validation image limitation is explicit: selected-run `artifacts/runtime/Dockerfile:1` adds libgl1/libglib2.0-0/libgomp1/libxcb1 over the validation image. This run-local image supplied the passing conversion evidence. The committed validation stage still needs those libraries for self-contained conversion. Existing DEV-F14-01 / CR-F14-05 acceptances in `pm-closeout.md:61` and `:68` retain DevOps ownership and next-conversion-feature follow-up; no additional duplicate finding is counted. Migration ordering is likewise accepted DEV-F14-02 (`pm-closeout.md:69`).

## Skips and FR3 self-review

No live deployment, dependency reinstall, image rebuild, service restart or database write was performed: audit uses exact manifest/report-cited raw artifacts and the current CI/migration/runbook source. New secrets/services are inapplicable. Original deployment limitations are preserved, not silently repaired. FR-DEV-01 has concrete selecting/skipping code and exact line citations; it is a deterministic wiring gap without needing CI access. Counts: critical 0, high 0, medium 1, low 0 new findings.
