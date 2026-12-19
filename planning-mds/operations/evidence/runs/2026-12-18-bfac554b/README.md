# Feature Evidence README — F0014-document-profile-model run 2026-12-18-bfac554b

## Run Summary

Feature action (`feature`, clean mode) for F0014 Document Profile model, run by Claude across the Architect, Backend, AI Engineer, Frontend (contracts), QE, DevOps, Code Reviewer, Security and PM roles.

Implemented:
- S0001–S0008: document profiles as release artifacts of `insurance-documents@1`, declared classification with corrections, released-profile selection with INTERPRET/CONTENT_ONLY job modes, recorded package completeness, two read routes, and the S0008 case command.
- Migration 0020 and the `brain-documents` package.

The delivery is on `feature/F0014-document-profile-model` (base `4a00a45`): implementation commit `a6e1746` plus the closeout commit. Not pushed.

## Status

`approved`: G0–G8 passed, operator G4 approve 2026-12-19, and the feature is archived at `planning-mds/features/archive/F0014-document-profile-model`. `latest-run.json` points here.

## Evidence Index

- `evidence-manifest.json`, `action-context.md`, `artifact-trace.md`, `gate-decisions.md`, `commands.log`, `lifecycle-gates.log`, `gate-state.json`
- G0 `g0-assembly-plan-validation.md`; G1 `g1-runtime-preflight.md`
- G2 `g2-self-review.md`, `test-plan.md`, `test-execution-report.md`, `coverage-report.md`, `deployability-check.md`, `g2-deployability-check.md`
- G3 `code-review-report.md`, `security-review-report.md`
- G4 `g4-approval-request.md`; G5 `signoff-ledger.md`; G6 `feature-action-execution.md`; G7 `kg-reconciliation.md`; G8 `pm-closeout.md`
- Raw outputs under `artifacts/` (suites, images, coverage, test-results, security, runtime Dockerfile, KG receipts)

## Validation Summary

- `validate-feature-evidence.py`: every stage G0–G6 passed through `run-gate.py`, then G7 and closeout. `validate-trackers.py` passed at G6 and G8. KG `validate.py --check-drift` and the plain `validate.py` passed at G8 (`lifecycle-gates.log`).
- Engine full suite: 2525 passed. Its 3 docker-calling tests pass on the host (13).
- Neuron full suite: 302 passed, 36 skipped (opt-in live proofs).
- S0008 case receipt: pass.
- Contract conformance: 604 cases, 0 mismatches.
- Scripts suites: pass. Lint and types: pass.
- Changed-line coverage: 92.8%.
- Scans: secrets clean, SAST triaged, dependencies clean after the filelock floor raise, DAST 7/7.

## Post-closeout CI fix (2026-12-19, PR #90)

PR #90 CI (`runtime-suites`, `contracts`) failed: the five F0014 modules and seven profiles cited `planning-mds/features/F0014-document-profile-model/PRD.md`, which the G8 archive move relocated, and the G2 recompile checks ran before the move. The references now point at the archived PRD.

- The module digests changed, so the exact dependency pins (`loss-run@1`, `loss-run-casualty@1`) were recomputed.
- `insurance-documents@1` recompiles to `ontrel:sha256-a9c4dbba…` (was `3678955c…`). `foundation@1` and `insurance-gl@1` are unchanged. The release had been installed only in test databases.
- KG recompile, coverage rewrite, drift check and `validate.py` all pass. The affected engine and neuron F0014 suites were re-run (`artifacts/postclose-*`).

Lesson (DEV/Architect): authored ontology content should cite references that survive the archive move, so recompile checks belong after it as well.

## Open Follow-ups

- CR-F14-01 (medium): retire or fence `enqueue_extraction` when F0015 binds templates. Owner: AI Engineer.
- CR-F14-02..05, QE-F14-01/02, DEV-F14-01/02, SEC-F14-01..04 (low): see the role reports.
- Reviewer independence for the shared worker path: operator decision at G4.
- ADR-0085: Accepted 2026-12-19 (operator, G4).
- Push and PR: not done. The branch is ready for the operator to push.
