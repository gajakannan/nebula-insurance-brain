# Artifact Trace — F0018 run 2026-12-28-90eafada

## Artifacts Read

- `planning-mds/BLUEPRINT.md`, `docs/agent-instructions.md`
- `planning-mds/features/F0018-canonical-commit-service-and-action-authorization/` (plan, commit design, database boundaries, contract inventory, STATUS, stories)
- `planning-mds/architecture/decisions/ADR-0086-authorized-canonical-orchestration-and-runtime-isolation.md`
- `planning-mds/security/authorization-review.md`
- `planning-mds/operations/evidence/runs/2026-12-28-0a3132af/plan-review-report.md`

## Artifacts Created Or Updated

- `planning-mds/features/F0018-canonical-commit-service-and-action-authorization/feature-assembly-plan.md` — reconciliations R21–R57 appended (archived at G8 under `planning-mds/features/archive/`)
- Closeout: `g4-approval-request.md`, `signoff-ledger.md`, `feature-action-execution.md`, `kg-reconciliation.md`, `pm-closeout.md`, `token-usage.json`
- Graph sources: `planning-mds/kg-source/bindings/`, `nodes/` and `features/F0018.yaml`; generated files in `planning-mds/knowledge-graph/`
- Gate and role reports: `g0-assembly-plan-validation.md`, `g1-runtime-preflight.md`, `g2-self-review.md`, `test-plan.md`, `test-execution-report.md`, `coverage-report.md`, `deployability-check.md`, `g2-deployability-check.md`, `code-review-report.md`, `security-review-report.md`
- The feature's `commit-design.md`, `database-boundaries.md`, `STATUS.md` and `GETTING-STARTED.md`
- Product source: see `artifacts/diffs/changed-files.txt` (the manifest's `changed_paths`)

## Generated Evidence

- `artifacts/kg-routing.json`, `artifacts/pre-build-graph.json`
- `artifacts/g2-*` (suites, contracts, browser, restore), `artifacts/test-results/`, `artifacts/coverage/`, `artifacts/security/`
- `artifacts/security-design-review.md` (FAIL) and `artifacts/security-design-re-review.md` (PASS)
- `artifacts/kg-reconciliation.json`, `artifacts/g7-reconcile.txt`, `artifacts/g8-*`

## External Or Global Evidence References

- None.

## Omissions And Waivers

- No waivers. At G5 and G8 the two reviewers changed the wording of three lines and one heading in their own reports, because the validators could not read them. No finding or verdict changed. Between G1 and G2 commands were not logged one by one. The final G2 commands were backfilled into `commands.log` in abbreviated form; their timestamps are the time of logging, not of execution. The commands of the G3 repeat were logged the same way. Development iterations are not listed. The scan reports of 06:09 stay because the security review cites them; the current ones are of 08:02.
