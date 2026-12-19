# F0014-S0006 — Record expected versus received package components

**Story ID:** F0014-S0006
**Feature:** F0014 — Document Profile model
**Title:** Record expected versus received package components
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** document intelligence engineer (Mateo)
**I want** to declare a policy package and have Nebula record which expected components were received, missing or not yet determinable
**So that** an endorsement listed in the forms schedule but never supplied is reported as an incomplete package, never as an absent exclusion.

## Context & Background

ADR-0039 rule 6 and master blueprint §107.4 require expected versus received, processing completeness and source freshness, with `INCOMPLETE` for a missing component and no negative fact. F0013 declared the GL expected-forms rule for this consumer: declarations, the trigger-matched coverage form (CG 00 01 occurrence, CG 00 02 claims-made) and every scheduled form or endorsement; an unknown trigger leaves the coverage form undetermined. Operator decision D4 (G1, 2026-12-17) sets the package boundary and `UNDETERMINED` behavior. EX-OWN-002 is the acceptance example. PM assumptions A7 to A10 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** Given a trusted submission that declares a package (policy identity, policy term, member document versions) with the GL policy-package profile, when it is accepted, then the package and a first completeness result are recorded with expected, received, missing and undetermined components, processing completeness per member, source freshness (latest member receipt time) and recorded time.
- [ ] **AC2:** Given all expected components received and the forms schedule's entries available, the result is `COMPLETE` with no missing or undetermined component.
- [ ] **AC3:** Given a forms schedule listing endorsement EX-ERP-01 and no member classified as that form, the result is `INCOMPLETE` and names the missing form by its scoped identifier (EX-OWN-002). No FactSlot answer, canonical fact or negative coverage fact is created (A10).
- [ ] **AC4:** Given a package whose forms-schedule member has no schedule entries yet, or whose coverage trigger is unknown, the result is `UNDETERMINED` with the undetermined component named, never `COMPLETE`; a known missing component still makes it `INCOMPLETE` (A7).
- [ ] **AC5:** Adding a member or receiving schedule entries records a new completeness result in recorded time; earlier results stay readable and unchanged.
- [ ] **AC6:** A member counts as received only when its declared classification names the component's document type and, for forms, the same scoped form identifier (issuer, form number and, when the expected component states one, edition); a different stated edition does not satisfy the component (A8, R5).
- [ ] **AC7:** Only a principal with submission authority in the tenant/knowledge base can declare or extend a package, and every member must belong to that tenant/knowledge base. A cross-scope member or missing authority is rejected, writes nothing and reveals nothing; accepted declarations write an audit record.
- [ ] **AC8:** Given a package with a recorded result, when a correction to a member's classification is accepted (S0004 AC4), then the correction's transaction records a new completeness result from the corrected classification whenever the result changes. A correction that removes a member's satisfaction of a component never leaves `COMPLETE` as the latest result. The earlier result stays readable and unchanged, no interpretation or reinterpretation job is enqueued and existing runs keep their selections (D5).
- [ ] **AC9:** A package has at most one member whose current classification is declarations. Declaring a package with two declarations members, or adding a declarations member to a package that already has one, is refused with `DECLARATIONS_MEMBER_DUPLICATE` and writes nothing (D6).
- [ ] **AC10:** Given that the current asserted coverage-trigger values across the package's declarations members contain more than one distinct value (contradictory assertions on one document version, or two declarations members after a correction), the coverage-form component is `UNDETERMINED` with reason `COVERAGE_TRIGGER_CONFLICT`. No trigger value is chosen and neither form is required in its place, so the conflict never yields `COMPLETE`; a known missing component still makes the package `INCOMPLETE` (D6, A7).
- [ ] **AC11:** A package declaration with no member is refused with `PACKAGE_MEMBERS_REQUIRED` and writes nothing. Members are never removed, so every recorded package keeps at least one member through which its authority is decided (D8).

## Edge Cases & Error Scenarios

A package without a forms-schedule member expects only the declarations and trigger-matched coverage form (F0013 rule). A duplicate member is ignored idempotently. A coverage form, forms schedule or endorsement submitted fresh is retained by a content-only job (S0005 AC8) and counts as received from its declared classification; its processing reads `NOT_INTERPRETED`, and a forms schedule without a `COMPLETE` run leaves the scheduled forms `UNDETERMINED` with reason `SCHEDULE_NOT_PROCESSED`. A correction that changes a member to a loss run leaves it a member that satisfies no component. A correction that gives a package a second declarations member is accepted, because a correction must state the truth about its document; the package then evaluates under AC10. Two declarations members with the same single trigger value are not a conflict. A loss run declared as a member is refused for a GL package (A11). A second package declared for the same policy and term is refused with a reason naming the existing package. Completeness never reads document content directly; schedule entries come from admitted assertions (A9).

## Interaction Contract

Entry point: the trusted document-submission entry point, extended to declare a package and add members, run as a `ServicePrincipal` with submission authority; completeness is recomputed on each package change, on receipt of schedule entries and in the transaction of any accepted correction to a member's classification (D5). Refused states: missing authority, cross-scope member, non-package profile, duplicate package, loss-run member, no member (`PACKAGE_MEMBERS_REQUIRED`), second declarations member (`DECLARATIONS_MEMBER_DUPLICATE`). Persistence evidence: a fresh read of the package returns the current completeness result and its history; audit records exist. No screen and no write route.

## Data Requirements

Package identity, policy identity and term, members, package profile; completeness state, expected/received/missing/undetermined components with scoped form identifiers, processing completeness, source freshness, recorded time. Storage and component encoding are Phase B decisions.

## Role-Based Visibility

Authorization: a `ServicePrincipal` with submission authority declares packages; tenant members read completeness through S0007. A missingness result reveals nothing about restricted evidence (ADR-0039 rule 3). See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic recomputation; append-only history; zero model calls. Recomputation time measured and recorded; no budget invented. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0003 (GL policy-package profile), S0004 (member classifications and corrections), S0005 AC8 (content-only retention of members without an extraction binding); F0013 expected-forms rule; F0006 assertion admission for schedule entries. Display is F0023.

## Out of Scope

Extracting forms-schedule entries from documents (F0016); matching components by content; completeness for loss runs or non-GL packages; display (F0022/F0023).

## Questions & Assumptions

No open business-rule question. Operator decisions D4 to D8 and PM assumptions A7 to A11 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run (run `2026-12-18-bfac554b`).
- [ ] PostgreSQL proof of `COMPLETE`, `INCOMPLETE` (EX-OWN-002), `UNDETERMINED`, history, correction recompute, trigger conflict and refusals.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
