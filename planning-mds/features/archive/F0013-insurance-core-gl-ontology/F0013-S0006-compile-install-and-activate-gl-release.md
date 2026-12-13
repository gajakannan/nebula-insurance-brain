# F0013-S0006 — Compile, install and activate the GL release

**Story ID:** F0013-S0006
**Feature:** F0013 — Insurance Core GL ontology
**Title:** Compile, install and activate the GL release
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** domain steward (Sameer)
**I want** the insurance-core and GL modules compiled into one composed release that pins `foundation@1` exactly, carries its projection mapping and is activated only when I have reviewed its impact report
**So that** every downstream profile, run and assessment pins one reproducible GL meaning, and nothing uses it before it is reviewed.

## Context & Background

ADR-0081 D3, D4 and D8 provide deterministic compile, append-only install and the reviewed activation gate. EX-ONT-005 describes a composed GL release. The GL interchange example proposes `hasLimit → HAS_LIMIT`, `hasForm → HAS_FORM` and `hasTrigger → HAS_TRIGGER`. PM assumption A9 fixes the release scope.

## Acceptance Criteria

- [x] **AC1:** Compiling the composed release twice from the same sources gives byte-identical `manifest.json`, `normalized.json`, `projection-mapping.json`, `release.ttl` and `release.jsonld`, committed under `ontology/releases/`. CI recompiles and compares.
- [x] **AC2:** The dependency lock pins `foundation@1` by its committed digest. Changing any foundation byte without a new foundation version is rejected with `DEPENDENCY_UNRESOLVED`; the foundation release is not modified.
- [x] **AC3:** The projection mapping lists every GL and insurance-core property as mapped (edge label, direction, endpoint types, required context) or omitted with a reason. `hasLimit`, `hasForm` and `hasTrigger` map to `HAS_LIMIT`, `HAS_FORM` and `HAS_TRIGGER`; derived inverses are omitted.
- [x] **AC4:** Install by a principal holding `ontology_release:install` writes all rows for the release in one transaction; reinstalling the same release reference is an idempotent no-op; an injected failure leaves no partial rows; a principal without the authorization grant is denied and the denial is audited.
- [x] **AC5:** The impact report against the tenant/KB's active predecessor is `complete`, lists every added term and constraint and reports unexamined populations (profiles, assessments, projections). Foundation term declarations and module digests show no change. The newly declared authoring-only role/party disjoint constraint on its current subject `foundation.party` is truthfully reported as `constraint_tightening` and included in the steward's reviewed report (feature-run reconciliations R6/R7).
- [x] **AC6:** Activation without an approved review whose digests match the installed candidate is rejected. An `OntologySteward` review and activation appends one selection row each, audited; a concurrent activation loser is refused with `SELECTION_CONFLICT`.
- [x] **AC7:** Rollback to the previous selection appends a new selection row; GL slots and versions committed under the GL release are not rewritten, and predicates still resolve by their recorded release reference.

## Edge Cases & Error Scenarios

The composed release carries `foundation@1` as a locked member at its committed digest: installing it never installs different foundation content, and a tenant/KB that already holds `foundation@1` reuses that module version by digest (Phase B reconciliation R2). A review bound to a different candidate digest cannot authorize activation. An impact analysis exceeding its bound is `incomplete` and blocks activation.

## Interaction Contract

Entry points: the existing `python -m brain_ontology.cli` compile, install, impact, review and activate commands with a verified bearer token (ADR-0081 D5). Allowed: install by ServicePrincipal with `install`; review and activate by `OntologySteward`. Refused: missing grant, uninstalled dependency, unmatched or incomplete report. Success writes append-only rows in one transaction; proof is a fresh read of the release, report, review and selection. Every decision, including denials, is audited with actor, release digest and outcome. No screen.

## Data Requirements

Composed release reference, module digests, dependency lock, projection mapping and digest, term-to-predicate-key map, impact report, review and selection rows. All use the F0012 tables and contracts; any schema change is a Phase B decision.

## Role-Based Visibility

Authorization reuses ADR-0081 D5. Install: ServicePrincipal with the existing grant. Review, activate and rollback: `OntologySteward`. Read: existing scoped `read`. No new role or grant. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Real PostgreSQL proof of atomic install, concurrency and audited selection. Compile and install times measured and recorded; no budget invented. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0001–S0005 (module content). F0012 compiler, install, impact and activation runtime.

## Out of Scope

An AGE projection writer (F0034); profile and template artifacts in the manifest (F0015); activation in any production tenant.

## Questions & Assumptions

No open business-rule question. PM assumption A9 is in the [PRD](PRD.md#risks--assumptions). Release naming and file layout are Phase B decisions.

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run.
- [x] Double-compile digest comparison, dependency-lock refusal, install rollback injection, concurrent activation and audit queries on PostgreSQL.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Implementation Evidence

Completed 2026-12-12 in feature run `2026-12-11-b713d54f`. All story ACs have observed proof in `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/test-execution-report.md`; required role provenance is in STATUS.md and the run signoff ledger.
