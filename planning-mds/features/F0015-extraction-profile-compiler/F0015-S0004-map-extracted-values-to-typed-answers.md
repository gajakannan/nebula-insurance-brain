# F0015-S0004 — Map extracted values to typed answers

**Story ID:** F0015-S0004
**Feature:** F0015 — Extraction Profile compiler
**Title:** Map extracted values to typed answers
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Not Started

## User Story

**As a** document intelligence engineer (Mateo)
**I want** one released mapping that turns an extracted field value into a predicate key and a typed answer with its basis, or into a named refusal that keeps the printed text
**So that** a limit read from a declarations page can support a fact under the F0018 check, and an unreadable value never becomes one.

## Context & Background

F0018 accepts a cited assertion only when it has the predicate key of the slot and its canonical answer. Extracted field names support nothing. It also refuses an assertion that states qualifiers, because no released mapping compares them, and a money answer carries its basis inside the value. The operator said not to weaken that check. Operator decision D2 covers the US conventions. PM assumptions A2, A6, A7, A9, A10 and A11 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** "$1,000,000" in the each-occurrence field of a profile that declares "$" as USD maps to the released limit predicate with amount 1000000, currency USD and the each-occurrence basis. The general aggregate and the products-completed operations aggregate map to the same predicate with their own bases and never to each other's.
- [ ] **AC2:** Conventions come from the released profile only, and the result records which convention was applied. An explicit different currency printed with the amount wins over the "$" convention. "01/02/2026" maps to 2026-01-02. A date that is impossible under the declared order, or has a two-digit year, gets no answer.
- [ ] **AC3:** The mapped answers for a limit, an effective date and a coverage trigger are accepted by the unchanged F0018 source check when cited for the matching slot, and rejected when cited for a slot with a different basis, predicate or answer.
- [ ] **AC4:** A deductible or retention maps only to the predicate the page names, with the basis the page states. When no basis is printed, the field gets no answer and the reason `BASIS_NOT_STATED` (A2).
- [ ] **AC5:** A trigger, type of change or limit basis that matches no code value or declared synonym gets no answer and the reason `VALUE_NOT_RECOGNIZED`, keeping the printed text (A7). The nearest code is never chosen.
- [ ] **AC6:** Named insured, issuing carrier, coverage form and affected coverage point at other entities. The mapping returns the printed text, the predicate or role it is for and the reason `REFERENCE_UNRESOLVED`. It never invents an entity identifier (A6). A policy number is identified by its carrier, so until the carrier is resolved it returns the printed text and the reason `IDENTIFIER_SCHEME_UNRESOLVED` (R2, R3).
- [ ] **AC7:** Each forms-schedule row maps to its own form number and edition, kept together as one pair. A number that matches the profile's ISO pattern gets the ISO issuer; any other number keeps its printed text with `IDENTIFIER_SCHEME_UNRESOLVED` (R1, R2). A row with no edition printed keeps its number and reports the edition as not stated.
- [ ] **AC8:** Every input field yields exactly one outcome: a typed answer, not stated, or one named refusal. Model confidence changes none of them.

## Edge Cases & Error Scenarios

"Included", "None", "N/A", "$1M" and a negative amount are rejected as unreadable amounts. A retroactive date printed on an occurrence policy is mapped as printed and not suppressed (A9). An endorsement that changes no limit reports the new limit as not stated, which is not an error (A10). A value with digits that differ from its cited text is rejected.

## Interaction Contract

Entry point: a pure function in the interpretation path; no human entry point. It stores nothing in F0015, so it has no audit event. F0016 persists its outcomes. Retry safety: the same input and profile version always give the same outcome.

## Data Requirements

Input: field name, printed value, evidence reference, compiled mapping. Output: predicate key, subject kind, typed answer with basis, convention applied, or refusal reason with printed text.

## Role-Based Visibility

Authorization: runs inside the worker for its own job. Mapping gives a value no authority: acceptance stays with F0018 and its permission checks. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic; no model, network or database call. Amounts are exact decimals, never floating point. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0002; F0007 typed answers; F0013 predicates; the F0018 source check, unchanged. Consumed by F0016, F0019 and F0024.

## Out of Scope

Writing assertions (F0016); resolving parties, forms and coverages to entities (F0017); changing the F0018 check; accepting facts.

## Questions & Assumptions

No open business-rule question. Operator decisions D1–D4 and the PM assumptions cited above are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [ ] Every AC above has a concrete observed proof in the later feature run.
- [ ] An outcome table for every v0.1 field, and accept and refuse proofs against the real F0018 check on PostgreSQL.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
