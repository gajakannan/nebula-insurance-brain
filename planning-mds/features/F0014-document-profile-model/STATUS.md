# F0014 — Document Profile model — Status

**Overall Status:** In Progress — feature run `2026-12-18-bfac554b` (clean; G0–G3 passed; awaiting G4 operator approval). Planned in `2026-12-17-0595a5ba`, reworked in `2026-12-17-7291e063`; the operator chose G0 reconciliation instead of a fresh plan-review (2026-12-18)
**Last Updated:** 2026-12-18
**Plan Run:** `2026-12-17-0595a5ba` (A+B, new); rework `2026-12-17-7291e063` (A+B, existing) after plan review `2026-12-17-dc5ddcff`
**Phase A:** Approved 2026-12-18 — operator token `approve-phase-a`; re-approved 2026-12-18 in rework run `2026-12-17-7291e063` (decisions D5–D8; 57 ACs)
**Phase B:** Approved 2026-12-18 — operator token `approve-phase-b` (ADR-0085 Proposed; story amendments R1–R6 confirmed); re-approved 2026-12-18 with rework reconciliation R7–R10 (operator token `approve-phase-b`, run `2026-12-17-7291e063`)

## Story Checklist

| Story | Title | Status |
|---|---|---|
| [F0014-S0001](F0014-S0001-author-and-validate-document-profiles.md) | Author and validate document profiles | Not Started |
| [F0014-S0002](F0014-S0002-author-vocabulary-only-loss-run-modules.md) | Author vocabulary-only loss-run modules | Not Started |
| [F0014-S0003](F0014-S0003-release-profiles-with-an-exact-ontology-release.md) | Release profiles with an exact ontology release | Not Started |
| [F0014-S0004](F0014-S0004-declare-document-classification-at-intake.md) | Declare document classification at intake | Not Started |
| [F0014-S0005](F0014-S0005-select-one-released-profile-before-extraction.md) | Select one released profile before extraction | Not Started |
| [F0014-S0006](F0014-S0006-record-expected-versus-received-package-components.md) | Record expected versus received package components | Not Started |
| [F0014-S0007](F0014-S0007-read-profile-selection-and-package-completeness.md) | Read profile selection and package completeness | Not Started |
| [F0014-S0008](F0014-S0008-prove-profile-cases-and-reproducible-delivery.md) | Prove profile cases and reproducible delivery | Not Started |

## Planning Deliverables

Phase A: PRD, personas, eight story files (57 ACs after rework run `2026-12-17-7291e063`; 52 originally) and the acceptance checklist. Phase B (approved 2026-12-18; re-approved 2026-12-18 in rework run `2026-12-17-7291e063`): [feature assembly plan](feature-assembly-plan.md), [document-profile design](document-profile-design.yaml), [vocabulary module design](vocabulary-module-design.yaml), proposed [ADR-0085](../../architecture/decisions/ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md), story amendments R1–R6, rework reconciliation R7–R10 (run `2026-12-17-7291e063`) and kg-source bindings. Contracts and schemas are specified in the plan and authored in the feature action.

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

## Required Signoff Roles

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

No entries yet. Execution evidence belongs under the feature run's operations evidence package.

## Deferred Non-Blocking Follow-ups

| Follow-up | Why deferred | Tracking link | Owner |
|---|---|---|---|
| `OPEN` / `TEMPLATE_AND_OPEN` route activation | Requires F0066's parity gate (ADR-0063, scope guard) | [F0066](../F0066-open-statement-extraction-and-signature-alignment/README.md) | Architect |
| Producing forms-schedule entries from documents | Interpretation runs own extraction | [F0016](../F0016-semantic-interpretation-runs/README.md) | Backend |
| Display of selections and incomplete packages | Screens are out of scope | [F0022](../F0022-document-360-and-native-evidence-review/README.md), [F0023](../F0023-minimal-entity-360/README.md) | Frontend |
| Profile editing workbench | No UI in v0.1 | [F0031](../F0031-document-and-extraction-profile-workbench/README.md) | Product Manager |
| Loss-run predicates and claims semantics | Vocabulary only in F0014 (D3a) | No owner yet — PM to assign at roadmap review | Product Manager |

## Tracker Sync Checklist

- [ ] Feature shard notes and dependencies updated; registry/roadmap compiled.
- [ ] Story index regenerated and story validation passes.
- [ ] Tracker validation passes.
- [ ] Required signoff matrix set by the Architect in Phase B.
