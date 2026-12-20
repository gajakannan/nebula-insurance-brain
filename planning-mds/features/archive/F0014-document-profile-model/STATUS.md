# F0014 — Document Profile model — Status

**Overall Status:** Done / Archived 2026-12-19 — feature run `2026-12-18-bfac554b` (clean; G0–G8 passed; operator G4 approve 2026-12-19). Planned in `2026-12-17-0595a5ba`, reworked in `2026-12-17-7291e063`
**Last Updated:** 2026-12-19
**Plan Run:** `2026-12-17-0595a5ba` (A+B, new); rework `2026-12-17-7291e063` (A+B, existing) after plan review `2026-12-17-dc5ddcff`
**Phase A:** Approved 2026-12-18 — operator token `approve-phase-a`; re-approved 2026-12-18 in rework run `2026-12-17-7291e063` (decisions D5–D8; 57 ACs)
**Phase B:** Approved 2026-12-18 — operator token `approve-phase-b` (ADR-0085 Proposed; story amendments R1–R6 confirmed); re-approved 2026-12-18 with rework reconciliation R7–R10 (operator token `approve-phase-b`, run `2026-12-17-7291e063`)

## Story Checklist

| Story | Title | Status |
|---|---|---|
| [F0014-S0001](F0014-S0001-author-and-validate-document-profiles.md) | Author and validate document profiles | Done |
| [F0014-S0002](F0014-S0002-author-vocabulary-only-loss-run-modules.md) | Author vocabulary-only loss-run modules | Done |
| [F0014-S0003](F0014-S0003-release-profiles-with-an-exact-ontology-release.md) | Release profiles with an exact ontology release | Done |
| [F0014-S0004](F0014-S0004-declare-document-classification-at-intake.md) | Declare document classification at intake | Done |
| [F0014-S0005](F0014-S0005-select-one-released-profile-before-extraction.md) | Select one released profile before extraction | Done |
| [F0014-S0006](F0014-S0006-record-expected-versus-received-package-components.md) | Record expected versus received package components | Done |
| [F0014-S0007](F0014-S0007-read-profile-selection-and-package-completeness.md) | Read profile selection and package completeness | Done |
| [F0014-S0008](F0014-S0008-prove-profile-cases-and-reproducible-delivery.md) | Prove profile cases and reproducible delivery | Done |

## Planning Deliverables

Phase A: PRD, personas, eight story files (57 ACs after rework run `2026-12-17-7291e063`; 52 originally) and the acceptance checklist. Phase B (approved 2026-12-18; re-approved 2026-12-18 in rework run `2026-12-17-7291e063`): [feature assembly plan](feature-assembly-plan.md), [document-profile design](document-profile-design.yaml), [vocabulary module design](vocabulary-module-design.yaml), proposed [ADR-0085](../../../architecture/decisions/ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md), story amendments R1–R6, rework reconciliation R7–R10 (run `2026-12-17-7291e063`) and kg-source bindings. Contracts and schemas are specified in the plan and authored in the feature action.

## Story × Role Progress

Feature run `2026-12-18-bfac554b`. Implementation cells reflect built slices with passing development proofs. QA and DevOps flip at G2 on the committed head, and Code Review and Security resolve at G3. Frontend is the regenerated contract delivery (no UI), so it is in scope only for S0007.

| Story | Backend | Frontend | AI | QA | DevOps | Code Review | Security | Overall |
|---|---|---|---|---|---|---|---|---|
| F0014-S0001 | done | not-in-scope | not-in-scope | done | done | PASS | PASS | done |
| F0014-S0002 | done | not-in-scope | not-in-scope | done | done | PASS | PASS | done |
| F0014-S0003 | done | not-in-scope | not-in-scope | done | done | PASS | PASS | done |
| F0014-S0004 | done | not-in-scope | done | done | done | PASS | PASS | done |
| F0014-S0005 | done | not-in-scope | done | done | done | PASS | PASS | done |
| F0014-S0006 | done | not-in-scope | done | done | done | PASS | PASS | done |
| F0014-S0007 | done | done | not-in-scope | done | done | PASS | PASS | done |
| F0014-S0008 | done | not-in-scope | done | done | done | PASS | PASS | done |

## Required Role Matrix

Set by the Architect in Phase B (plan run `2026-12-17-0595a5ba`); see the [assembly plan](feature-assembly-plan.md#required-role-matrix).

| Role | Required | Why Required | Set By | Date |
|---|---|---|---|---|
| Backend Developer | Yes | Compiler, migration 0020, `brain_documents` services, routes | Architect (Phase B) | 2026-12-18 |
| AI Engineer | Yes | Neuron submitter, worker lease and content-only job branch (no model or prompt change) | Architect (Phase B; rework) | 2026-12-18 |
| Quality Engineer | Yes | Selection, completeness and refusal cases on PostgreSQL | Architect (Phase B) | 2026-12-18 |
| Code Reviewer | Yes | Contract, runtime and migration review | Architect (Phase B) | 2026-12-18 |
| Security Reviewer | Yes | New read routes, multi-artifact authorization, empty-member fail-closed and ingest-only content jobs | Architect (Phase B; rework) | 2026-12-18 |
| DevOps | Yes | CI release checks and migration in the Compose stack | Architect (Phase B) | 2026-12-18 |
| Frontend Developer | Yes | Generated contract delivery only; no UI | Architect (Phase B) | 2026-12-18 |
| Architect | Yes | G0 reconciliation and ADR-0085 proof | Architect (Phase B) | 2026-12-18 |

## Story Signoff Provenance

| Story | Role | Reviewer | Verdict | Evidence | Date | Notes |
|---|---|---|---|---|---|---|
| F0014-S0001 | Backend Developer | Claude / Backend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0001 | AI Engineer | Claude / AI Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0001 | Frontend Developer | Claude / Frontend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0001 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/test-execution-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0001 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/code-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0001 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/security-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0001 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/deployability-check.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0001 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g0-assembly-plan-validation.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0002 | Backend Developer | Claude / Backend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0002 | AI Engineer | Claude / AI Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0002 | Frontend Developer | Claude / Frontend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0002 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/test-execution-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0002 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/code-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0002 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/security-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0002 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/deployability-check.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0002 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g0-assembly-plan-validation.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0003 | Backend Developer | Claude / Backend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0003 | AI Engineer | Claude / AI Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0003 | Frontend Developer | Claude / Frontend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0003 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/test-execution-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0003 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/code-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0003 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/security-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0003 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/deployability-check.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0003 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g0-assembly-plan-validation.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0004 | Backend Developer | Claude / Backend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0004 | AI Engineer | Claude / AI Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0004 | Frontend Developer | Claude / Frontend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0004 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/test-execution-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0004 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/code-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0004 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/security-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0004 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/deployability-check.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0004 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g0-assembly-plan-validation.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0005 | Backend Developer | Claude / Backend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0005 | AI Engineer | Claude / AI Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0005 | Frontend Developer | Claude / Frontend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0005 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/test-execution-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0005 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/code-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0005 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/security-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0005 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/deployability-check.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0005 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g0-assembly-plan-validation.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0006 | Backend Developer | Claude / Backend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0006 | AI Engineer | Claude / AI Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0006 | Frontend Developer | Claude / Frontend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0006 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/test-execution-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0006 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/code-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0006 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/security-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0006 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/deployability-check.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0006 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g0-assembly-plan-validation.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0007 | Backend Developer | Claude / Backend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0007 | AI Engineer | Claude / AI Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0007 | Frontend Developer | Claude / Frontend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0007 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/test-execution-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0007 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/code-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0007 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/security-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0007 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/deployability-check.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0007 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g0-assembly-plan-validation.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0008 | Backend Developer | Claude / Backend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0008 | AI Engineer | Claude / AI Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0008 | Frontend Developer | Claude / Frontend Developer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g2-self-review.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0008 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/test-execution-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0008 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/code-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0008 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/security-review-report.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0008 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/deployability-check.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |
| F0014-S0008 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-18-bfac554b/g0-assembly-plan-validation.md | 2026-12-19 | feature run 2026-12-18-bfac554b; G4 approved |

## Closeout Summary

- Implemented 2026-12-18/19 in feature run `2026-12-18-bfac554b` (head `a6e1746` plus closeout); archived 2026-12-19.
- Tests: engine full suite 2525 passed (3 docker-calling restore tests pass on the host, 13); neuron full suite 302 passed (36 opt-in live skips); S0008 case command pass; contract conformance 604 cases, 0 mismatches; changed-line coverage 92.8%.
- Defects found and fixed in-run: `verify_content.py` reads on pre-0020 databases; four regression expectations (route set, bundle count, reason enumeration, 0017 fingerprint); neuron `filelock` advisories (floor raised).
- Residual risks: CR-F14-01 (explicit-profile harness path, F0015); SEC-F14-01/02 (F0026); same-agent author and reviewer for the shared worker path, acknowledged by the operator at G4.
- Independent review (run `2026-12-19-a3c50660`) found SEC-FR14-01 and ARC-F14-01 (high), ARC-F14-02, FR-DEV-01 and PM-FR14-01 (medium) and ARC-F14-03 (low); all six were fixed and re-proved on the feature branch (feature run README, Review remediation).
- Scope delivered: S0001–S0008, 57/57 ACs; no screen, role, resource type or grant added. ADR-0085 Accepted 2026-12-19.

## Deferred Non-Blocking Follow-ups

| Follow-up | Why deferred | Tracking link | Owner |
|---|---|---|---|
| `OPEN` / `TEMPLATE_AND_OPEN` route activation | Requires F0066's parity gate (ADR-0063, scope guard) | [F0066](../../F0066-open-statement-extraction-and-signature-alignment/README.md) | Architect |
| Producing forms-schedule entries from documents | Interpretation runs own extraction | [F0016](../../F0016-semantic-interpretation-runs/README.md) | Backend |
| Display of selections and incomplete packages | Screens are out of scope | [F0022](../../F0022-document-360-and-native-evidence-review/README.md), [F0023](../../F0023-minimal-entity-360/README.md) | Frontend |
| Profile editing workbench | No UI in v0.1 | [F0031](../../F0031-document-and-extraction-profile-workbench/README.md) | Product Manager |
| Loss-run predicates and claims semantics | Vocabulary only in F0014 (D3a) | No owner yet — PM to assign at roadmap review | Product Manager |
| CR-F14-01 fence or retire `enqueue_extraction` | Harness-only explicit-profile path | [F0015](../../F0015-extraction-profile-compiler/README.md) | AI Engineer |
| SEC-F14-01/02 provisioning order and package read timing | Pre-existing F0002 pattern; accepted for v0.1 | [F0026](../../F0026-v0-1-hardening-golden-corpus-and-authx-tests/README.md) | Security |
| QE-F14-01 CLI-level package command tests | Functions behind `main()` are proved | [F0026](../../F0026-v0-1-hardening-golden-corpus-and-authx-tests/README.md) | Quality Engineer |
| DEV-F14-01 Docling libraries in `neuron-validation` | Run-local layer used in this run | Next conversion-touching feature | DevOps |

## Tracker Sync Checklist

- [x] Feature shard notes and dependencies updated; registry/roadmap compiled.
- [x] Story index regenerated and story validation passes.
- [x] Tracker validation passes.
- [x] Required signoff matrix set by the Architect in Phase B.
