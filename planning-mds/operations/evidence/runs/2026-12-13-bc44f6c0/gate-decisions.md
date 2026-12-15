# Gate Decisions — F0013-insurance-core-gl-ontology run 2026-12-13-bc44f6c0 (drift-reconcile)

| Gate | Decision | Reviewer | Date | Evidence |
|---|---|---|---|---|
| G0 | PASS — existing plan reconciled with remediation section RM-01..RM-12 covering all 37 feature-review findings; ordered validation passed | Claude / Architect | 2026-12-13 | g0-assembly-plan-validation.md; feature-assembly-plan.md (Drift-Reconcile Remediation) |
| G1 | PASS — compose stack healthy, run image built, container imports and PostgreSQL reachable; ordered validation passed | Claude / DevOps | 2026-12-13 | g1-runtime-preflight.md |
| G2 | PASS — committed head c7faf0c proven on cold images: 2454/2454 engine (3 runtime-blocked restore cases passed on unchanged retry), 46/46 ACs mapped to passing JUnit nodes, 96.0% changed-line coverage, four scan classes clean, deployability proven | Claude / Quality Engineer | 2026-12-14 | g2-self-review.md; test-plan.md; test-execution-report.md; coverage-report.md; deployability-check.md; artifacts/test-results/ac-proof-map.json |

Pre-G0: RM-01 (FR-OPS-01) was completed on 2026-12-13 with operator authorisation. Tag `evidence/F0013-base` on `9cf9de4` was pushed, and main CI run 49119349473 (attempt 2) passed all 6 jobs.

G2 notes: the full suite's three backup/restore cases need the Docker CLI, which the validation image lacks. They were classified as runtime-blocked and re-run unchanged on the host, where they passed. A mis-invoked combined scripts run (missing `-c engine/pyproject.toml`) was re-run with the CI invocations; its log is kept as history.

The pre-commit hook needed a fresh `coverage-report.yaml`, so `--write-coverage-report` ran before G7. F0013 is already archived, so no path moves; the report is rewritten at G8 as the procedure requires.

| G3 | PASS WITH RECOMMENDATIONS — independent Code and Security reviews of final head `1de6d09` (code re-reviewed at `7ba736c` plus the CI-only delta). Code: 0 critical, 0 high, 0 medium, 1 open low (CR-R6, the ADR-0084 decision for the operator at G4); FR-CR-01 closed by an independent review of the PR #85 delta. Security: 0 critical, 0 high; SEC-01's advisories reclassified at raw severity (1 critical, 3 high, 1 low), all resolved; open: R8 (medium, outside F0013, escalated to the operator), R7 and the R9 host-install half (low, outside F0013, follow-ups) | Claude / independent Code Reviewer; Claude / independent Security Reviewer | 2026-12-14 | code-review-report.md; security-review-report.md |

G3 cycles: the first reviews of `c7faf0c` raised lows CR-R1..R7 and SEC-R6/R9/R10. Those were fixed in `737f69e`. The full suite on `737f69e` exposed a defect in my own CR-R2 assertion, fixed in `7ba736c`. CR-R8 (two CI lines over 120 characters) was fixed in `1de6d09`. Both reviewers re-verified each delta. No critical or high finding arose in any cycle.

G4 preparation: the standard profile computes ACCEPTABLE (code and security: 0 critical, 0 high); `g4-approval-request.md` is written. Operator decision: recorded below.

## G4 Operator Approval

Decision: APPROVED. On 2026-12-14 the operator answered the concrete approval request (`g4-approval-request.md`):
- **G4:** `Approve`.
- **ADR-0084:** `Accept ADR-0084`. The status changes Proposed → Accepted at the G8 archive checkpoint, recording this decision and the CR-R6 rule.
- **SEC-R8:** `Redact + track`. The values in the two F0001 gitleaks reports are redacted in a separate commit, and rotation is recorded as an operator-owned follow-up. History is not rewritten.
- **Push and PRs:** `Push both + PRs` after G8. Claude will not merge.

Recorder: Claude / Product Manager. The standard policy is ACCEPTABLE (code 0 critical / 0 high; security 0 critical / 0 high), so no high-severity mitigation token is needed. The PM accepts the remaining non-blocking recommendations with owners: SEC-R7 (Architect), the SEC-R9 host install (DevOps) and SEC-R8 rotation (operator, with DevOps + Security).

| G4 | APPROVED — explicit operator `Approve`; standard policy ACCEPTABLE | Operator; Claude / Product Manager | 2026-12-14 | g4-approval-request.md; artifacts/g4-allowed-outcome.json |

| G5 | PASS — all 49 story/role signoffs re-recorded for this run, with reviewer, ISO date and evidence under the run folder. The two WITH RECOMMENDATIONS roles carry named PM acceptances | Claude / Product Manager | 2026-12-14 | signoff-ledger.md; STATUS.md Story Signoff Provenance |

| G6 | PASS candidate judgment — G0–G5 proof complete; changed_paths equal the committed base..head diff; no closeout mutation; approved prior run untouched | Claude / Quality Engineer | 2026-12-14 | feature-action-execution.md; evidence-manifest.json |

| G7 | PASS — all 14 changed sources bound (the conftest binding was added here); symbols, decisions and drift checks pass; planning recall 0.8462 with 2 test-harness files missed and reported | Claude / Architect | 2026-12-14 | kg-reconciliation.md; artifacts/kg-reconciliation.json |

| G8 | APPROVED PM closeout — archive checkpoint attested (no-op move; trackers repaired; ADR-0084 Accepted); prior run superseded; latest-run.json written; closeout validators recorded by the runner | Claude / Product Manager | 2026-12-14 | pm-closeout.md; signoff-ledger.md; kg-reconciliation.md |
