# F0014-S0003 — Release profiles with an exact ontology release

**Story ID:** F0014-S0003
**Feature:** F0014 — Document Profile model
**Title:** Release profiles with an exact ontology release
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** domain steward (Sameer)
**I want** the GL and loss-run profiles digest-pinned into a composed ontology release that contains every module they name, and activated only through my review of its impact report
**So that** every selection and run can cite one immutable, reviewed release, and a rollback stops new use without erasing history.

## Context & Background

F0012 reserved the `profiles` slot of `ontology-release-manifest/v1` and the reviewed-impact-report activation gate (ADR-0045, ADR-0081). Master blueprint §112 requires profile hashes in the release and pinning every run to an ontology/profile release. Operator decisions D3, D3a and D3b (G1, 2026-12-17) set the released set. PM assumption A6 is in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** The composed release lists every released profile in its `profiles` slot with reference and digest, and contains every module each profile names as a base or conditional module. The released set is: GL declarations, GL coverage form, GL forms schedule and GL endorsement profiles plus a GL policy-package profile, a property loss-run profile, and a casualty loss-run profile with a workers-comp conditional module.
- [ ] **AC2:** Compiling the release refuses, with a named reason, a profile that names a module absent from the release, a profile that fails S0001 validation, and two overlapping profiles (S0001 AC5).
- [ ] **AC3:** Compiling the same sources twice produces a byte-identical manifest and digest; changing one profile's content without a new version is refused as a version conflict.
- [ ] **AC4:** The impact report for the candidate release lists added, changed and removed profiles with their digests in addition to the module changes F0012 already reports.
- [ ] **AC5:** A `ServicePrincipal` with the existing install grant installs the release for one tenant/knowledge base; it cannot activate it. An `OntologySteward` activates it only with a recorded review of that report (F0012 gate); activation without that review is rejected. Each install, review and activation writes the existing audit record.
- [ ] **AC6:** With the release active, the active release's profiles are the only ones eligible for selection in that tenant/knowledge base; another tenant or knowledge base without an activation has none.
- [ ] **AC7:** A rollback by an `OntologySteward` makes the rolled-back release's profiles ineligible for future selection. Profiles, selections and runs that cite it remain readable and unchanged (A6).

## Edge Cases & Error Scenarios

Activating a release while an interpretation job is in flight does not change that job's selection (S0005). Installing the same release twice is idempotent and writes no second release. A release with an empty `profiles` slot remains valid (existing releases) but offers nothing to select, so selection refuses with a no-profile reason.

## Interaction Contract

Entry point: the F0012 compile, install, review and activate/roll-back command-line and service entry points; no new route. Install runs as a `ServicePrincipal` holding the existing `install` grant; review, activation and rollback run as an `OntologySteward` in one tenant/knowledge base. Refused states: missing grant, unreviewed report, cross-tenant/knowledge-base target. Persistence evidence: a fresh read of the active release shows its profile references and digests; each action has its audit record.

## Data Requirements

Release manifest profile references and digests; module membership; impact-report profile changes; release selection history. Whether loss-run and GL modules share one composed release is a Phase B decision.

## Role-Based Visibility

`ServicePrincipal` installs; `OntologySteward` reviews, activates and rolls back; tenant members read the active release through existing scoped reads. No new role or grant; authorization uses the existing F0012 grants. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic compile and digests. Zero model calls. Install and activation measured and recorded; no budget invented. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0001, S0002; F0012 release runtime and activation gate; F0013 `insurance-gl@1` modules.

## Out of Scope

Extraction-template and compiler artifacts in the release (F0015); automatic reinterpretation after activation; tenant-specific profile extensions.

## Questions & Assumptions

No open business-rule question. Operator decisions D3, D3a, D3b and PM assumption A6 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run (run `2026-12-18-bfac554b`).
- [ ] PostgreSQL proof of install, refused activation without review, activation and rollback.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
