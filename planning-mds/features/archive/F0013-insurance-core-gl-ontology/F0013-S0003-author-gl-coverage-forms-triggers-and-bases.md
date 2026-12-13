# F0013-S0003 — Author GL coverage, forms, triggers and limit bases

**Story ID:** F0013-S0003
**Feature:** F0013 — Insurance Core GL ontology
**Title:** Author GL coverage, forms, triggers and limit bases
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** domain steward (Sameer)
**I want** a `general-liability` module declaring GL coverage, form identifiers, the occurrence and claims-made triggers and every §24 limit basis
**So that** a GL coverage can state its form, trigger and limits in production vocabulary, and an aggregate can never be read as an occurrence limit.

## Context & Background

Master blueprint §24 sketches GL coverage with `hasForm`, `hasTrigger` and `hasLimit`, and lists ten limit basis values. Operator decision D3 (G1, 2026-12-12) declares `Occurrence`, `ClaimsMade` and all ten bases. PM assumptions A4–A6 settle basis applicability, the retroactive date and form identity.

## Acceptance Criteria

- [x] **AC1:** A `general-liability` module validates with zero errors and declares exact dependencies on `foundation@1` and `insurance-core@1`. GL coverage is a subclass of the insurance-core Coverage class, and standalone GL and a BOP liability section both use it without sharing a contract identity (EX-PC-002).
- [x] **AC2:** GL coverage has `hasForm`, `hasTrigger` and `hasLimit`, each with domain, range, cardinality and `temporal_kind`. `hasForm` has an inverse that is declared but derived; `hasLimit` is the qualified money predicate of S0004 and has no inverse (Phase B reconciliation R1, ADR-0084 D3).
- [x] **AC3:** `Occurrence` and `ClaimsMade` are the two trigger values. A `ClaimsMade` coverage has a retroactive-date property with its own `temporal_kind`. An `Occurrence` coverage with a retroactive date is rejected as a declared violation at stage `example-validation`.
- [x] **AC4:** All ten §24 limit basis values (EachOccurrence, GeneralAggregate, ProductsCompletedOperationsAggregate, PersonalAdvertisingInjury, DamageToPremisesRented, MedicalExpense, PerPerson, PerAccident, PerClaim, Aggregate) are declared as distinct values with definitions. Each definition names the lines the basis usually applies to. The values are disjoint: no basis is inferred to be another.
- [x] **AC5:** A form is identified by issuer, form number and edition. CG 00 01 and CG 00 02 are recorded as form identifiers only. No form wording is stored in the module, release or examples.
- [x] **AC6:** No admission rule restricts a basis by coverage. An example GL limit with basis `PerPerson` validates structurally, and its consumer-defined applicability is documented as an F0065 `NOT_APPLICABLE` case rather than a module error.

## Edge Cases & Error Scenarios

A coverage with two triggers violates the `hasTrigger` maximum cardinality at example validation. A form identifier missing its edition is malformed. Two editions of one form number are distinct identifiers. An aggregate value never satisfies an each-occurrence requirement (EX-PC-008, proven in S0005/S0007).

## Interaction Contract

Entry point: the existing offline validation command and the `example-validation` stage on example snapshots. Files only; no database effect, editable state or audit record.

## Data Requirements

GL coverage class, form identifier parts, trigger values, retroactive date, limit basis values and their definitions. Term IDs, edge labels and encodings are Phase B decisions.

## Role-Based Visibility

No runtime principal is involved and no authorization decision is made. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic validation output. Zero network calls or model calls. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0001 and S0002 (insurance-core Coverage, CoverageForm, CoverageTrigger, Limit, LimitBasis).

## Out of Scope

Extended reporting periods, layered limits, attachment points and shared aggregates (§107.2 reserves them); form wording; auto and umbrella coverage modules.

## Questions & Assumptions

No open business-rule question. Operator decision D3 and PM assumptions A4–A6 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run.
- [x] Positive GL module fixture and one negative fixture per rejection rule.
- [x] Disjointness check over the ten bases.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Implementation Evidence

Completed 2026-12-12 in feature run `2026-12-11-b713d54f`. All story ACs have observed proof in `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/test-execution-report.md`; required role provenance is in STATUS.md and the run signoff ledger.
