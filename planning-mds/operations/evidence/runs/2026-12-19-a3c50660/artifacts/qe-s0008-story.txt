# F0014-S0008 — Prove profile cases and reproducible delivery

**Story ID:** F0014-S0008
**Feature:** F0014 — Document Profile model
**Title:** Prove profile cases and reproducible delivery
**Priority:** High
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** persistence engineer (Ingrid)
**I want** the profile, selection and completeness cases proved on PostgreSQL with reproducible release delivery and documented semantic examples
**So that** F0015, F0016, F0022 and F0023 can build on profile behavior that has observed evidence, not only design text.

## Context & Background

The product instructions require a glossary definition, worked example, boundary case and owning links for each introduced concept in `planning-mds/examples/README.md`, reusing EX-GL-001 where it fits. EX-OWN-002 is the ADR-0039 acceptance example; master blueprint §7 and §83 give the loss-run composition cases.

## Acceptance Criteria

- [ ] **AC1:** One documented command runs, on PostgreSQL, these cases with expected outcomes: GL declarations selection; property versus casualty loss-run module sets (§7) and casualty with workers-comp conditional module (§83), each retained by a content-only job with no run; `NO_PROFILE`, `NO_ACTIVE_RELEASE` and `AMBIGUOUS_PROFILE`; and a classification correction that leaves the earlier run's selection unchanged, each with the audit records it expects.
- [ ] **AC2:** The same command submits every package member fresh through the trusted entry point (declarations interpreted; coverage form, forms schedule and endorsement retained by content-only jobs) and proves EX-OWN-002 (`INCOMPLETE` with EX-ERP-01 named and no negative fact), a `COMPLETE` package, an `UNDETERMINED` package with an unprocessed schedule, a correction that turns `COMPLETE` into `INCOMPLETE` with the earlier result kept (D5), a `COVERAGE_TRIGGER_CONFLICT` package (D6) and refused `DECLARATIONS_MEMBER_DUPLICATE` and `PACKAGE_MEMBERS_REQUIRED` declarations (D6, D8).
- [ ] **AC3:** Recompiling the composed release from committed sources is byte-identical in CI, and a modified profile without a new version is rejected by the check.
- [ ] **AC4:** Glossary entries, worked examples and boundary cases for document profile, document classification assertion, profile selection and package completeness are recorded with owning story and contract links, and the semantic-examples validation passes.
- [ ] **AC5:** Existing document delivery, interpretation and commit tests still pass, legacy runs with free-text profile strings remain readable, and changed executable code has at least 80% coverage.

## Edge Cases & Error Scenarios

A case that depends on forms-schedule entries seeds a synthetic `COMPLETE` run and its schedule assertions for the content-only forms-schedule member through the existing run-import and assertion admission path, inside the isolated proof database only, and labels them synthetic (A9). No F0014 runtime entry point creates a schedule run; F0016 does. A failure in any case fails the command with the case name. Examples stay outside any frozen holdout.

## Interaction Contract

Entry point: a documented developer/CI command that provisions an isolated PostgreSQL database, installs and activates the release, and runs the cases. Test fixtures only; no production data. Persistence evidence: the command's machine-readable results and CI log.

## Data Requirements

Synthetic documents and classifications, packages, seeded schedule entries, expected outcomes per case. Fixture formats are Phase B decisions.

## Role-Based Visibility

Authorization cases run under test principals for `ServicePrincipal`, `OntologySteward` and tenant members in two tenants/knowledge bases to prove isolation. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic results; zero model or external network calls. Runtime measured and recorded. At least 80% changed executable-code coverage.

## Dependencies

S0001 to S0007; F0012/F0013 release runtime; semantic-examples validation.

## Out of Scope

Live model interpretation (F0016, F0024); golden-corpus labeling (F0026); screen tests (F0022, F0023).

## Questions & Assumptions

No open business-rule question. Operator decisions D5 to D8 and PM assumption A9 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run (run `2026-12-18-bfac554b`).
- [ ] Case results and CI reproducibility logs retained in the feature run evidence.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
