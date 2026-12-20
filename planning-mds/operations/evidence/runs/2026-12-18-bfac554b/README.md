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

## Review remediation (2026-12-19, independent review run `2026-12-19-a3c50660`)

An independent feature review of PR #90 (Codex, review run `2026-12-19-a3c50660`) returned CONDITIONALLY DONE with 2 high, 3 medium and 1 low finding. Each was confirmed against the code and fixed. Raw outputs are in `artifacts/fr-remediation/`.

| Finding | Fix | Proof |
|---|---|---|
| SEC-FR14-01 (high): a member committed between member discovery and the body load appeared in an authorized package read | `GET /packages/{id}` is pinned to one result sequence. It authorizes the current members plus every artifact that result names, and `package_view` refuses to build a body naming any artifact outside the authorized set. | `test_s0007_ac3_member_added_mid_read_never_leaks` passes. The same interleaving on `b8cf066` returned the restricted member's ID (`unfixed-b8cf066-race-witness.txt`). |
| ARC-F14-01 (high): rebuilding a release in place excluded its own lock from profile version history | The compiler checks every committed `profiles.json` lock, the release's own included (ADR-0085 D1 wording). An unchanged rebuild is still byte-identical. | `test_s0003_ac3_in_place_rebuild_refuses_changed_profile` passes. It fails on `b8cf066` (`unfixed-b8cf066-regressions.txt`). `compile --check` ×3 is byte-identical (`compile-check.txt`). |
| ARC-F14-02 (medium): a malformed package ID returned 422 with validation detail | `/packages/` gets the documented sanitized 400, as `/content/` does | The uniform-404 test asserts 400 with no detail or echo for both routes; it fails on `b8cf066` |
| FR-DEV-01 (medium): neuron F0014 PostgreSQL suites never ran in CI | A new runtime-stack step runs `test_f0014_submission.py` and `test_f0014_cases.py` with `BRAIN_MIGRATION_ADMIN_URL` and `BRAIN_REQUIRE_POSTGRES=1`. The engine F0014 step also requires PostgreSQL. | The PR #90 CI run |
| PM-FR14-01 (medium): the archived AC checklist still read Not started | Each of the 57 rows now cites its proving tests (66 test names, all checked to exist). S0003 AC3, S0007 AC3 and S0008 AC3 are marked re-proved. | `acceptance-criteria-checklist.md` |
| ARC-F14-03 (low): endpoint and authoring-schema nodes were orphaned | F0014 now links both endpoints (`affects`) and the three new schemas (`uses_schema`); S0001 and S0007 link the ones they use | `validate.py`: 0 orphan nodes |

Verification after the fixes:

- Engine full suite on PostgreSQL: 2527 passed. Its 3 docker-calling restore tests fail in the container (`docker: command not found`) and pass on the host (13 passed, `engine-restore-host.txt`).
- Engine ruff, ruff format and mypy (CI targets): clean.
- KG: scripts tests 234 passed; symbols, decisions, coverage, drift and `validate.py` all pass.

Evidence drift recorded rather than rewritten: `security-review-report.md` (G3) described package authorization as complete, and SEC-F14-02 there covered only response timing on the same metadata-first read. The interleaving was missed. The G3 report stays as written; this section supersedes its authorization claim.

## Open Follow-ups

- CR-F14-01 (medium): retire or fence `enqueue_extraction` when F0015 binds templates. Owner: AI Engineer.
- CR-F14-02..05, QE-F14-01/02, DEV-F14-01/02, SEC-F14-01..04 (low): see the role reports.
- Reviewer independence for the shared worker path: operator decision at G4.
- ADR-0085: Accepted 2026-12-19 (operator, G4).
- Push and PR: not done. The branch is ready for the operator to push.
