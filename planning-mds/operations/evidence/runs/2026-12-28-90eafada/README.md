# Feature Evidence README — F0018-canonical-commit-service-and-action-authorization run 2026-12-28-90eafada

## Run Summary

Feature action for F0018 (clean mode), started 2026-12-28 from `main` at `e85b165`, closed 2026-12-29. All ten stories are Done and the feature is archived.

## Status

`approved`. G0 to G8 passed; the operator approved at G4.

## Evidence Index

- `evidence-manifest.json`, `action-context.md`, `artifact-trace.md`, `gate-decisions.md`, `commands.log`, `lifecycle-gates.log`
- Gates: `g0-assembly-plan-validation.md`, `g1-runtime-preflight.md`, `g2-self-review.md`, `g2-deployability-check.md`, `g4-approval-request.md`, `signoff-ledger.md`, `feature-action-execution.md`, `kg-reconciliation.md`, `pm-closeout.md`
- Role reports: `test-plan.md`, `test-execution-report.md`, `coverage-report.md`, `deployability-check.md`, `code-review-report.md`, `security-review-report.md`

## Validation Summary

See `lifecycle-gates.log` and `gate-state.json`.

## After Closeout

- 2026-12-29: the operator accepted ADR-0086. `pm-closeout.md`, `kg-reconciliation.md` and the G7 and G8 rows were written before that and still say Proposed.
- 2026-12-29: the operator asked for a commit and a push to a feature branch. The gate records were written on the uncommitted working tree.
- 2026-12-29: the first CI run on the branch (`52586946386`, commit `235b7a9`) failed the `brain_domain` package coverage gate at 78.1%; the limit is 80%. The run had measured changed-line coverage over all suites, not the per-package gates of CI. Unit tests in `engine/packages/brain-domain/tests/test_commits.py` bring it to 89.0%. No product code changed.
- 2026-12-29: the second CI run (`52592602382`, commit `ef54e8c`) failed two SQLite cases of `neuron/tests/integration/test_document_process_recovery.py` and passed when that job was run again. The test gave its worker a 2-second lease, which a slow machine can lose before the injected crash; the same test had failed in CI before F0018. The lease is now 60 seconds and the test expires the crashed worker's lease itself. All five crash points pass under the CPU load that failed the old test, and on PostgreSQL. No product code changed.

## Open Follow-ups

See `pm-closeout.md`, section "Deferred Follow-ups".
