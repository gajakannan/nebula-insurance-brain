# F0013 Feature Evidence — run 2026-12-13-bc44f6c0 (drift-reconcile)

## Run Summary

This is a drift-reconcile rerun of approved run `2026-12-11-b713d54f`, made because feature review `2026-12-13-89b8cdfd` returned CONDITIONALLY DONE (0 critical, 1 high, 15 medium, 21 low). The operator chose a full rerun covering all 37 findings. Lifecycle action: `feature` (G0–G8). Source base `85d19c2`, committed head `1de6d09` on branch `fix/F0013-review-remediation`.

## Status

`approved`. Run `2026-12-11-b713d54f` is superseded at G8.

## Evidence Index

- `evidence-manifest.json`: schema v1, `rerun_of` `2026-12-11-b713d54f`, `head_ref` `1de6d09`
- `action-context.md`, `artifact-trace.md`, `gate-decisions.md`, `commands.log`, `lifecycle-gates.log`, `gate-state.json`
- G0 `g0-assembly-plan-validation.md`; G1 `g1-runtime-preflight.md`
- G2 `g2-self-review.md`, `test-plan.md`, `test-execution-report.md`, `coverage-report.md`, `deployability-check.md` (and `g2-deployability-check.md`), `frontend-contract-review.md`, `artifacts/backend-self-review.md`
- G3 `code-review-report.md`, `security-review-report.md`
- G4 `g4-approval-request.md`, `artifacts/g4-allowed-outcome.json`
- G5 `signoff-ledger.md`; G6 `feature-action-execution.md`; G7 `kg-reconciliation.md`; G8 `pm-closeout.md`
- Raw evidence for the final head is under `artifacts/`. Superseded heads are kept under `artifacts/head-c7faf0c/`, `artifacts/head-737f69e/` and `artifacts/head-7ba736c/`.

## Validation Summary

- Engine: 2454/2454 (2451 on the cold image plus 3 restore cases on the unchanged host retry)
- ACs: 46/46 passing nodes
- Changed-line coverage: 51/51 (100%)
- Conformance: 604 cases and 1812 results
- Offline wheel and sdist probe: pass
- Releases: both byte-identical on Python 3.14.4 and 3.13
- Scans: four classes clean on the final head
- KG: reconciliation complete (14/14 bound, planning recall 0.8462)
- Every validator per gate is recorded in `lifecycle-gates.log`

## Open Follow-ups

See `pm-closeout.md` → Deferred Follow-ups:
- F0013-SEC-R8: credential rotation, operator-owned; redacted in `c6b4ad3`
- F0013-SEC-R7: KG caller extraction
- F0013-SEC-R9: host-install hashes
- RM-12: framework pin bump to adopt nebula-agents `77e75e8`

Branch CI has not run yet. The operator approved pushing and opening PRs after G8.
