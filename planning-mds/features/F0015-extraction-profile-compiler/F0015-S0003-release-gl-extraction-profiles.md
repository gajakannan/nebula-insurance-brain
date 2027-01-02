# F0015-S0003 — Release the GL extraction profiles

**Story ID:** F0015-S0003
**Feature:** F0015 — Extraction Profile compiler
**Title:** Release the GL extraction profiles
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Not Started

## User Story

**As a** domain steward (Sameer)
**I want** the GL declarations, endorsement and forms-schedule profiles released as part of a new composed ontology release, with an impact report that shows what changes
**So that** I can review the new meaning before use, existing releases stay exactly as they were, and nothing goes live before its output can be stored.

## Context & Background

F0014 binds only `gl-declarations` to a two-field proof template; `gl-endorsement` and `gl-forms-schedule` have no extraction binding and run content-only. Released versions cannot change, so new bindings need new profile versions and a new composed release. The release manifest already reserves empty template and compiler slots, and the impact report lists extraction profiles as unexamined. Operator decision D1 keeps the new release inactive until F0016 can store its output. ADR-0045 is settled for compiled profiles in Phase B. PM assumptions A8 and A13 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** A new composed release contains new versions of the GL declarations, endorsement and forms-schedule document profiles, each bound to one compiled extraction profile by version and digest. The manifest lists the compiled artifacts and the compiler identity.
- [ ] **AC2:** The three released profiles cover every field of the [v0.1 field list](PRD.md#v01-field-list), and no field outside it.
- [ ] **AC3:** Every release that existed before F0015 recompiles byte-identically and still resolves, including the `gl-limits-a@1` binding.
- [ ] **AC4:** The compile is rejected when a binding names a missing compiled profile, when a digest differs, when the compiled profile was built against a different ontology release, or when a released version has different content. Each refusal has its own reason.
- [ ] **AC5:** The impact report lists added, changed and removed extraction profiles, fields, mappings and conventions against the predecessor. Extraction profiles and templates are no longer reported as unexamined.
- [ ] **AC6:** Installation writes the release, its compiled extraction profiles (migration 0023, R6) and an audit event, and activates nothing. F0015 ends with the new release inactive in every shared knowledge base (D1); activation keeps the F0012 reviewed-impact-report gate.
- [ ] **AC7:** If the release is activated before F0016 can store mapped output, a job that selects a compiled profile keeps its published content and ends with one named refusal before any model call. It writes no assertion, review item or fact (A13).

## Edge Cases & Error Scenarios

The coverage-form, policy-package and loss-run profiles keep their current versions and no extraction binding. Rolling back to the predecessor release restores its selections; recorded jobs keep the selection they were made with.

## Interaction Contract

Entry points: the F0012 compile, install, impact-report and activation commands. Persistence evidence: a fresh database read shows the installed release, its digests and its audit event, and shows the active release unchanged. Refusals write no release row.

## Data Requirements

Composed release manifest with profile, template and compiler slots; impact-report rows; installation audit event; refusal reason.

## Role-Based Visibility

Authorization: installation and activation follow the existing F0012 release authority; activation requires an `OntologySteward`. No new role is created. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic release bytes; PostgreSQL proof for installation and the inactive state. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0002; F0012 release lifecycle; F0014 document profiles. Consumed by S0006, S0007 and F0016.

## Out of Scope

Activating the release in a shared knowledge base; loss-run extraction; new ontology modules or predicates.

## Questions & Assumptions

No open business-rule question. Operator decisions D1–D4 and the PM assumptions cited above are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [ ] Every AC above has a concrete observed proof in the later feature run.
- [ ] PostgreSQL install, impact-report, refusal and early-activation proofs.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
