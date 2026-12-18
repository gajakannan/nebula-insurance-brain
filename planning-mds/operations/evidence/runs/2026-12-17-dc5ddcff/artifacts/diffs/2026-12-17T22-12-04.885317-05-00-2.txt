# F0013-S0005 — Declare GL completeness and expected forms

**Story ID:** F0013-S0005
**Feature:** F0013 — Insurance Core GL ontology
**Title:** Declare GL completeness and expected forms
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** document intelligence engineer (Mateo)
**I want** the GL complete-limit requirement and the expected-forms rule declared as constraints for named consumers
**So that** F0065 can report `UNKNOWN` for a missing limit and F0014 can report an `INCOMPLETE` package, without a missing value ever blocking a canonical commit.

## Context & Background

Master blueprint §82 shows a `min_cardinality` limit constraint that is not a universal commit gate. ADR-0039 rule 6 and §107.4 require expected-versus-received package completeness. Operator decision D4 (G1, 2026-12-12) makes the expected forms schedule-driven. EX-ONT-002, EX-PC-008 and CASE-04 give the expected behavior.

## Acceptance Criteria

- [x] **AC1:** The complete-limit requirement is a constraint with stage `assessment-preconditions`, consumer F0065 guideline assessment, applicability (the selected GL coverage and basis), severity and data basis `asserted`. No GL constraint has stage `canonical-admission` for an absent limit, so a commit is never rejected because a limit is absent.
- [x] **AC2:** On an example snapshot with a GL coverage and no limit, structural validation passes and the complete-limit constraint reports a missing input. The documented outcome for the consumer is `UNKNOWN`, never zero, false or a negative fact (EX-ONT-002).
- [x] **AC3:** On an example snapshot with a valid aggregate but no each-occurrence limit, the supplied-value checks pass and the complete-limit constraint for an each-occurrence requirement fails; the aggregate never satisfies it (EX-PC-008).
- [x] **AC4:** A malformed supplied amount is rejected by the supplied-value check, which is distinct from the missing-input result in AC2 (malformed-amount versus missing-limit boundary). Example validation reads files only, so it writes no audit record.
- [x] **AC5:** The expected-forms rule is a constraint with stage `consumer-defined`, consumer F0014 package completeness, and this content: a GL package expects its declarations, the coverage form matching its trigger (CG 00 01 for `Occurrence`, CG 00 02 for `ClaimsMade`) and every form or endorsement its forms schedule lists.
- [x] **AC6:** On example snapshots, a package whose schedule lists an endorsement that was not supplied is reported incomplete for that component; a complete package reports no missing component. Neither result creates a negative coverage fact (§107.4 acceptance example).

## Edge Cases & Error Scenarios

A package with no forms schedule expects only the declarations and the trigger-matched coverage form. A coverage with an unknown trigger cannot select its coverage form; the rule reports the form as undetermined, not missing. Conflicting limit values are a `CONFLICT` for the consumer, distinct from missing (F0065).

## Interaction Contract

Entry point: the `example-validation` stage on example snapshots, run offline by a developer or CI. Files only; no database effect. F0014 and F0065 execute these constraints in their own features. No editable state or audit record.

## Data Requirements

Constraint stage, consumer, applicability, severity, nonconformance action and data basis; expected-component kinds (declarations, coverage form, scheduled form or endorsement). The representation of the expected-forms rule is a Phase B decision.

## Role-Based Visibility

No runtime principal is involved and no authorization decision is made. Missingness results reveal nothing about restricted evidence or a denied permission (ADR-0039 rule 3). See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic validation output. Zero network calls or model calls. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0003 (GL coverage, forms, triggers, bases), S0004 (money predicates). Consumers F0014 and F0065 execute the rules later.

## Out of Scope

Executing the rules on real packages (F0014) or assessments (F0065); recording received components; extraction.

## Questions & Assumptions

No open business-rule question. Operator decision D4 and PM assumption A7 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run.
- [x] Missing-limit, missing-occurrence, malformed-amount and incomplete-package example runs with expected outcomes.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Implementation Evidence

Completed 2026-12-12 in feature run `2026-12-11-b713d54f`. All story ACs have observed proof in `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/test-execution-report.md`; required role provenance is in STATUS.md and the run signoff ledger.
