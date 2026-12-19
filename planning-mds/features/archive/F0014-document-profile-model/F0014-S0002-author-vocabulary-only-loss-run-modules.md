# F0014-S0002 — Author vocabulary-only loss-run modules

**Story ID:** F0014-S0002
**Feature:** F0014 — Document Profile model
**Title:** Author vocabulary-only loss-run modules
**Priority:** High
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** domain steward (Sameer)
**I want** a loss-run base module, property and casualty extensions and a workers-comp conditional module declared as reviewed vocabulary
**So that** loss-run profiles can name real released modules and prove different module sets per line of business, without claiming any extraction semantics yet.

## Context & Background

Master blueprint §7 shows property and casualty loss-run profiles loading different modules; §8 lists the base (identity, financials, status) and each extension's concepts; §83 shows a workers-comp conditional module. Operator decisions D3a and D3b (G1, 2026-12-17) make F0014 author them as vocabulary only. Insurance-core declares `Claim` and `Loss` as vocabulary that "the claims module owns" (F0013).

## Acceptance Criteria

- [ ] **AC1:** Four modules validate on the F0012 authoring path: a loss-run base, a property extension, a casualty extension and a workers-comp conditional module. Each depends on exact module versions (`module@version#sha256`), never a floating version.
- [ ] **AC2:** The base declares the §8 base concepts (loss-run document, claim entry, identity, financials, status). The property extension declares location, cause of loss, property damage, CAT event, business interruption and contents. The casualty extension declares claimant, injury, attorney, litigation, medical and indemnity.
- [ ] **AC3:** The workers-comp module declares a workers-comp claim class and only further terms with a Domain Steward-sourced definition (A12); its manifest lists the source of every term.
- [ ] **AC4:** Loss-run claim and loss classes specialize the insurance-core `Claim` and `Loss` classes. Redeclaring either class, or any term that duplicates an insurance-core term, is rejected.
- [ ] **AC5:** No loss-run module declares a FactSlot predicate, a constraint or a projection mapping. Every class definition states that it is declared vocabulary only, and an attempt to add a predicate is refused by the module's validation fixture.
- [ ] **AC6:** Compiling the four modules twice gives byte-identical normalized output and digests; each term has a stable IRI that a later label edit does not alter (§112). Validation and compile are offline and write no audit record.

## Edge Cases & Error Scenarios

A property-extension term that already exists in insurance-core (for example a location) reuses or specializes the existing term instead of declaring a second one. A term whose definition cannot be sourced is left out and recorded as omitted, not invented. A module that depends on itself or on another extension is refused (extensions depend only on the base and shared modules).

## Interaction Contract

Entry point: the F0012 authoring and compile commands, run by a developer, the Domain Steward or CI over the module files. Files only; no database effect, no editable runtime state, no audit record. Installation and activation are S0003.

## Data Requirements

Module IDs, versions and dependencies; term IDs, labels, definitions, parents, source references. Module identifiers, namespaces and term local names are Phase B decisions.

## Role-Based Visibility

No runtime principal is involved and no authorization decision is made. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic compile output. Zero network or model calls. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

F0012 authoring runtime; F0013 insurance-core module (`Claim`, `Loss`). Consumed by S0003 and the loss-run profiles in S0001.

## Out of Scope

Loss-run predicates, money semantics, claim lifecycle, constraints, projections and extraction; claims-module runtime semantics; other lines of business.

## Questions & Assumptions

No open business-rule question. Operator decisions D3a, D3b and PM assumption A12 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run (run `2026-12-18-bfac554b`).
- [ ] A §8 concept-to-term mapping list with each source and any omission reason.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
