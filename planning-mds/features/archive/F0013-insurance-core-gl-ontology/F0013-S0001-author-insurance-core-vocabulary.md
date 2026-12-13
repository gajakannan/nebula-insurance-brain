# F0013-S0001 — Author the insurance-core vocabulary

**Story ID:** F0013-S0001
**Feature:** F0013 — Insurance Core GL ontology
**Title:** Author the insurance-core vocabulary
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** domain steward (Sameer)
**I want** every master blueprint §23 insurance-core class declared exactly one time in a versioned module on top of the foundation release
**So that** later modules, profiles and assessments name one defined term for each insurance meaning, and roles are never confused with party types.

## Context & Background

Master blueprint §23 lists about 29 insurance-core classes; operator decision D2 (G1, 2026-12-12) declares all of them, with FactSlot predicates only for the GL slice. Foundation already defines Account, Party, Organization, Place, Role and role assignments (ADR-0070, F0012). PM assumptions A2 and A3 settle how role-like classes and classes outside the slice are declared.

## Acceptance Criteria

- [x] **AC1:** An `insurance-core` module, authored against `ontology-module-authoring/v1`, validates with zero errors and declares an exact `module@version#sha256` dependency on `foundation@1`. A range, `latest` or missing digest is rejected with `DEPENDENCY_UNRESOLVED`.
- [x] **AC2:** Each master blueprint §23 class other than Account is declared exactly once, with a non-empty definition, an `en-US` preferred label, parents, at least one example reference and at least one regression-case reference that resolve. A checked list maps every §23 name to its term ID, or to the reused foundation term for Account.
- [x] **AC3:** Account is not redeclared: insurance-core terms reference `foundation.account`. A module that declares a second term whose definition digest or preferred label duplicates a foundation term is rejected with a stable error naming both terms.
- [x] **AC4:** Insured, Broker, Carrier, MGA and Underwriter are subclasses of `foundation.role`, not of `foundation.party` or `foundation.organization`, and their definitions state that a party plays them through a role assignment. A closure query over the release shows no party, person or organization is inferred to be any of these classes.
- [x] **AC5:** Role kinds that foundation lacks (carrier, MGA) are declared in insurance-core as values of `foundation.role-kind`. Existing foundation role kinds (first named insured, broker of record, underwriter and others) are reused, not duplicated.
- [x] **AC6:** Quote, Binder, Renewal, Claim, Loss, Premium, Rate, Exposure, Risk and UnderwritingDecision declare no property, predicate, constraint or projection row. Each definition states that runtime semantics are not yet assigned and names the §21 module expected to own them.
- [x] **AC7:** Location specializes `foundation.place`. Every insurance-core property declares `temporal_kind` (`STATE`, `EVENT` or `ETERNAL`), and validation lists every error in deterministic order with no partial output.

## Edge Cases & Error Scenarios

A §23 name with no term ID fails the AC2 mapping check. A role class declared under `foundation.party` fails AC4. Authoring a Carrier term with predicates that make it an organization type fails AC4. An unresolved example path is an AC2 error naming the term.

## Interaction Contract

Entry point: the existing offline validation command run by a developer or CI on authored module files. It reads files only and has no database effect. Success is exit 0 with a validation summary; failure is a non-zero exit with the complete error list. No editable state, save action or audit record exists.

## Data Requirements

Module ID, version, exact foundation dependency; term IDs, labels, definitions, parents, examples and regression references; role-kind values. Term IDs, namespaces and file layout are Phase B decisions.

## Role-Based Visibility

No runtime principal is involved and no authorization decision is made. Role classes and role kinds confer no access (EX-PC-011). See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic validation output on repeated runs. Zero network calls, database connections, parses or model calls. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

F0012 authoring schema and `foundation@1`. S0002 adds the insurance-core relations to the same module.

## Out of Scope

Claims, financial, rating, exposure and underwriting-decision semantics; property, auto, umbrella and workers' compensation modules; any workbench (F0030).

## Questions & Assumptions

No open business-rule question. Operator decision D2 and PM assumptions A2 and A3 are in the [PRD](PRD.md#risks--assumptions). Term IDs and the role-kind identifiers are Phase B decisions.

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run.
- [x] §23 mapping list, positive module fixture and one negative fixture per rejection rule.
- [x] Closure query showing no party is typed by a role class.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Implementation Evidence

Completed 2026-12-12 in feature run `2026-12-11-b713d54f`. All story ACs have observed proof in `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/test-execution-report.md`; required role provenance is in STATUS.md and the run signoff ledger.
