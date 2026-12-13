# F0013-S0004 — Register qualified GL money predicates

**Story ID:** F0013-S0004
**Feature:** F0013 — Insurance Core GL ontology
**Title:** Register qualified GL money predicates
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** persistence engineer (Ingrid)
**I want** GL limits, deductibles and retentions registered as release-backed predicates whose money values require an exact amount, a currency and a basis
**So that** no GL monetary value is stored without the context that gives it meaning, and different bases or currencies are never combined.

## Context & Background

ADR-0039 rule 4 requires exact decimal money with ISO 4217 currency and a basis qualifier where the predicate needs one. ADR-0077 D2/D3 and ADR-0081 D6 serve predicate contracts from an installed release; the shipped registry sets `basis_required` for money values. The F0012 [legacy inventory](../F0012-foundation-ontology/legacy-slot-type-inventory.md) leaves three pilot limit slot types to F0013.

## Acceptance Criteria

- [x] **AC1:** GL limit, deductible and retention properties each declare an explicit predicate (namespace, local name, major), cardinality, value type `money`, declared qualifiers, member-key source and `temporal_kind`. Each key is valid under the ADR-0077 grammar and unique in the release.
- [x] **AC2:** After the release is installed in a tenant/KB and prepared, each GL key resolves to its contract. The same key with an uninstalled release reference, or any undeclared GL key, stays `PREDICATE_UNREGISTERED`.
- [x] **AC3:** A FactSlot commit for a GL money predicate without a basis is rejected with `BASIS_REQUIRED` before any write. A missing currency, a binary floating-point amount or a negative amount is rejected with its stable error code. A value whose `basis` differs from its slot's `basis` qualifier (for example an aggregate amount committed to an each-occurrence slot) is rejected with `BASIS_QUALIFIER_MISMATCH` when the answer is canonicalized. No row is written on rejection, and a commit by a principal without the existing commit permission is denied before slot resolution (Phase B rework amendment R4).
- [x] **AC4:** Limits with different bases on one coverage occupy different FactSlots (EachOccurrence and GeneralAggregate are separate). A deductible and a retention are different predicates, never the same slot with a flag.
- [x] **AC5:** A valid commit stores the exact decimal amount, currency and basis under the existing commit audit record, and a fresh read returns the same values. Two values in different currencies are never converted or combined.
- [x] **AC6:** Committing to `sys` and `fnd` predicates and existing STATE commits behaves exactly as before; the F0007, F0008 and F0012 suites pass unchanged.
- [x] **AC7:** The legacy slot types `limit`, `each_occurrence_limit` and `general_aggregate_limit` are each mapped to a GL predicate key, or marked unmapped with a reason, in an inventory. No legacy `fact_slot` row is backfilled or rewritten.

## Edge Cases & Error Scenarios

An amount with more fractional digits than the currency's declared scale is refused, not rounded. A limit committed with basis `PerPerson` on a GL coverage is admitted; its applicability is the consumer's decision (S0003 AC6). An absent limit creates no slot and no error (S0005).

## Interaction Contract

Entry point: the existing FactSlot resolution and commit service boundary (F0007/F0008), called by a ServicePrincipal holding its existing commit grant after the release is installed. Refused states: no installed release, missing basis or currency, malformed amount. Success writes one version in one transaction; proof is a fresh read of the slot and version. Audit follows the existing commit audit. No screen or editable form.

## Data Requirements

Predicate key parts, cardinality, value type, qualifiers, member-key source, basis requirement and `temporal_kind`; money amount, currency and basis. Encodings, scale rules and error codes reuse the shipped contracts; any new code is a Phase B decision.

## Role-Based Visibility

ServicePrincipal commits with its existing authorization grant only; F0013 adds no grant or permission. Unverified, cross-tenant and cross-KB principals are refused before any slot resolution. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Real PostgreSQL proof of refusals and commits. Deterministic contract derivation from the release. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0003 (GL limit vocabulary), S0006 (installed release). F0007 registry, F0008 temporal commit, F0012 release-backed registry.

## Out of Scope

Currency conversion; financial components of §107.3; claims money; canonical admission enforcement (F0018).

## Questions & Assumptions

No open business-rule question. PM assumption A8 governs legacy rows. Predicate namespaces and local names are Phase B decisions.

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run.
- [x] Registry, refusal and commit tests on PostgreSQL, with unchanged F0007/F0008/F0012 suites.
- [x] Legacy slot-type inventory committed.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Implementation Evidence

Completed 2026-12-12 in feature run `2026-12-11-b713d54f`. All story ACs have observed proof in `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/test-execution-report.md`; required role provenance is in STATUS.md and the run signoff ledger.
