# F0014-S0001 — Author and validate document profiles

**Story ID:** F0014-S0001
**Feature:** F0014 — Document Profile model
**Title:** Author and validate document profiles
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** domain steward (Sameer)
**I want** document profiles authored against one validated contract that names their classification keys, ontology modules, sections and expected package components
**So that** a profile that names a missing module, omits a route or overlaps another profile is refused before it can change any interpretation.

## Context & Background

Master blueprint §7 lists the classification keys a profile may depend on; §83 shows base and conditional modules; ADR-0063 requires `interpretation_route` per section; ADR-0039 rule 6 requires expected forms, pages and attachments. Operator decisions D1 and D3 (G1, 2026-12-17) set the v0.1 profile set. PM assumptions A1, A3 and A4 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** A profile with a stable ID, an integer version, a document type, at least one base module, at least one section and a route on every section validates, and its normalized form and content digest are identical across two validations of the same file.
- [ ] **AC2:** Validation rejects, each with a distinct named reason: a missing document type; a missing or non-integer version; a section without `interpretation_route`; a route value outside `TEMPLATE`, `OPEN`, `TEMPLATE_AND_OPEN`; and an unknown top-level field.
- [ ] **AC3:** A conditional module entry keyed on a classification key the profile does not declare, or on a value that is not a term of the target release, is rejected with a named reason (§83 shape).
- [ ] **AC4:** A section declaring `OPEN` or `TEMPLATE_AND_OPEN` validates as stored data, but validation for a v0.1 release refuses it with a reason naming F0066's parity gate (A4).
- [ ] **AC5:** Two profiles in the same profile set whose match keys can both match one classification are refused as overlapping, naming both profile IDs (A1). Profiles that differ in a declared key value do not overlap.
- [ ] **AC6:** A package profile declares its expected components as kinds (declarations, trigger-matched coverage form, scheduled forms and endorsements) consistent with the F0013 expected-forms rule. A non-package profile that declares expected components is refused (A11).
- [ ] **AC7:** Validation is offline: it reads files only, makes zero network or model calls and writes no database row or audit record.

## Edge Cases & Error Scenarios

A profile that keys a conditional module on line of business but declares no line-of-business match key is refused (AC3). The same profile ID and version with different content is refused as a version conflict; a changed profile needs a new version. An empty sections list is refused. A profile that names a module version not present in the target release is refused at release time (S0003), not here, when validation runs without a release.

## Interaction Contract

Entry point: the profile validation command (F0012 authoring command-line pattern), run by a developer, the Domain Steward or CI over authored profile files. Files only; no editable runtime state, no database effect, no audit record. Success prints the normalized digest; failure lists every named reason and exits non-zero.

## Data Requirements

Profile ID, version, digest, classification match keys and values, base modules, conditional modules per key value, sections with `interpretation_route`, expected package components, reference slot for the F0015 extraction profile. The file format, field names and reason codes are Phase B decisions.

## Role-Based Visibility

No runtime principal is involved and no authorization decision is made. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic output and digests. Zero network or model calls. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

F0012 authoring and release runtime; F0013 expected-forms rule. Consumed by S0003 (release) and S0005 (selection).

## Out of Scope

Compiling extraction templates (F0015); runtime activation of `OPEN` routes (F0066); profile editing UI (F0031); tenant-specific extensions.

## Questions & Assumptions

No open business-rule question. Operator decisions D1, D3 and PM assumptions A1, A3, A4, A11 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run (run `2026-12-18-bfac554b`).
- [ ] One positive fixture and one negative fixture per refusal reason.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
