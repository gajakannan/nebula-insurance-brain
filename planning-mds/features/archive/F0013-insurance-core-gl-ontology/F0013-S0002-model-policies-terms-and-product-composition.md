# F0013-S0002 — Model policies, terms and product composition

**Story ID:** F0013-S0002
**Feature:** F0013 — Insurance Core GL ontology
**Title:** Model policies, terms and product composition
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** domain steward (Sameer)
**I want** the insurance-core relations between policies, policy terms, accounts, submissions, programs, products, coverages and endorsements declared with exact cardinality and scoped identifiers
**So that** a policy term belongs to exactly one account, a package product is never mistaken for a coverage, and two carriers' equal policy numbers stay distinct.

## Context & Background

ADR-0070 and F0012 decision D2 assign Policy, PolicyTerm, Submission, Program and their account and program links to F0013. Master blueprint §107.2 requires stable policy identity, distinct terms and endorsement operations; §107.3 and ADR-0039 rule 5 require scoped identifiers. Cedar Bridge cases EX-PC-002, EX-PC-003, EX-PC-016, EX-PC-019 and EX-PC-020 illustrate the expected behavior.

## Acceptance Criteria

- [x] **AC1:** A policy has one or more policy terms, and each policy term belongs to exactly one policy. Both are declared with `temporal_kind`, domain, range and cardinality. A second policy on one term is a declared `maxCardinality` violation at stage `canonical-admission`, and an example snapshot with one is rejected by example validation.
- [x] **AC2:** Each policy belongs to exactly one account (`foundation.account`). The constraint is declared with consumer, stage `canonical-admission`, applicability, severity and data basis. An example snapshot with a policy in two accounts fails it, and one with no named-insured role still keeps its owning account (EX-PC-016, EX-PC-020).
- [x] **AC3:** A policy number is a scoped identifier with issuer (carrier), identifier type and value (ADR-0039 rule 5). Two policies with the same number from different carriers remain two policies with distinct identities in the example snapshot (EX-PC-003).
- [x] **AC4:** A program links to its master and local policies and belongs to one account. A policy links to at most one program. The program never becomes the policy's account (EX-PC-019).
- [x] **AC5:** A product (for example a BOP or standalone GL) is composed of coverages through a declared composition relation. A product is not a subclass of Coverage, and no coverage is inferred from a product label (EX-PC-002).
- [x] **AC6:** A submission links to its account and the policy terms it requests. Requested terms stay distinct from issued terms: no relation infers an issued term from a submission (EX-PC-005).
- [x] **AC7:** An endorsement amends exactly one policy term and declares an operation (`add`, `replace`, `delete` or `amend`) and the affected provision or scope. An endorsement with no operation or no amended term is rejected by example validation; the endorsement never rewrites the term it amends. Offline validation reads files only, so it writes no audit record and makes no authorization decision.

## Edge Cases & Error Scenarios

A policy whose first named insured role has ended keeps its account (EX-PC-020). A bare policy number without an issuer is a malformed identifier at example validation. An endorsement that changes a limit for one scheduled location leaves other locations' limits unchanged (§107.2 acceptance example) — S0007 proves it on the example snapshot.

## Interaction Contract

Entry point: the existing offline validation command and the `example-validation` stage run on example snapshots. Files only; no database effect. `canonical-admission` constraints are declared contracts that F0017/F0018 execute; F0013 does not enforce them on commits. No editable state or audit record.

## Data Requirements

Relations and cardinality for policy, term, account, program, product, coverage, submission and endorsement; identifier scheme, type and value; endorsement operation codes and affected scope. Predicate keys and value encodings are Phase B decisions.

## Role-Based Visibility

No runtime principal is involved and no authorization decision is made. Account and policy relations grant no access or permission; reach and decision rights stay with the F0002-successor amendment (ADR-0070 §5). See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic validation output. Zero network calls or model calls. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0001 (insurance-core classes). F0012 foundation account and role vocabulary.

## Out of Scope

Identifier resolution and merge (F0017); admission enforcement (F0018); endorsement interpretation and time-mention resolution (F0016, F0025); umbrella attachment (EX-PC-007, unassigned).

## Questions & Assumptions

No open business-rule question. The relations follow ADR-0070 and the Cedar Bridge cases; PM assumption A7 assigns constraint execution. Exact predicate keys are Phase B decisions.

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run.
- [x] Positive and negative example snapshots per relation and constraint.
- [x] EX-PC-002, EX-PC-003, EX-PC-016, EX-PC-019 and EX-PC-020 rows on production IRIs.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Implementation Evidence

Completed 2026-12-12 in feature run `2026-12-11-b713d54f`. All story ACs have observed proof in `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/test-execution-report.md`; required role provenance is in STATUS.md and the run signoff ledger.
