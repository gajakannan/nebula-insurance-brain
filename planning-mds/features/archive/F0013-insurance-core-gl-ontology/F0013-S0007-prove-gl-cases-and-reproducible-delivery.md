# F0013-S0007 — Prove GL cases and reproducible delivery

**Story ID:** F0013-S0007
**Feature:** F0013 — Insurance Core GL ontology
**Title:** Prove GL cases and reproducible delivery
**Priority:** High
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** persistence engineer (Ingrid)
**I want** the GL-owned teaching cases, time and name conventions, RDF export and runtime compatibility proven on the production release
**So that** F0014, F0015, F0017, F0024 and F0065 can build on a GL release whose behavior has observed evidence.

## Context & Background

F0012 PRD assumption A4 moved Cedar Bridge cases EX-PC-016, EX-PC-018, EX-PC-019 and EX-PC-020 to F0013. EX-PC-002, EX-PC-004, EX-PC-008, EX-ONT-002 and EX-ONT-005 name F0013 as an owner. ADR-0064 and ADR-0066 assign `temporal_kind`, policy-period conventions and name kinds to F0013. Scope guard P-2 keeps time-mention resolution out of v0.1 (PM assumption A10).

## Acceptance Criteria

- [x] **AC1:** EX-PC-002, EX-PC-004, EX-PC-016, EX-PC-018, EX-PC-019 and EX-PC-020 run on production insurance-core and GL IRIs with their expected and forbidden rows, and the `semantic_examples` and `semantic_rdf --require` gates pass. The illustrative namespace remains only in historical fixtures.
- [x] **AC2:** Every insurance-core and GL property declares `temporal_kind`. The policy-period time-of-day and time-zone conventions (for example 12:01 a.m. standard time at the named insured's address) are declared vocabulary a document's time context can cite; no time mention is resolved by this feature.
- [x] **AC3:** F0013 declares the name kinds (legal, trade, former, abbreviation, informal) as code values for the name carrier's `name_kind` under ADR-0066, and documents that program and other entity names use the `sys` name predicates; product names are code-value labels. A name never contributes to term or entity identity (Phase B reconciliation R3).
- [x] **AC4:** The composed release exports to RDF Turtle and JSON-LD that are isomorphic, and the declared subclass and inverse entailments are present. Domain and range export as validation-only annotations, so no reasoner infers a type from them.
- [x] **AC5:** EX-GL-001 and its cases use the production GL predicates for the each-occurrence limit, basis and currency with the same expected outcomes as before. Example and glossary entries for each new concept are maintained in `planning-mds/examples/README.md`.
- [x] **AC6:** The full engine test suite, F0011 contract conformance for any new or widened payload and the KG gates pass. Executable code added by this feature has at least 80% coverage, and compile and install timings are recorded.

## Edge Cases & Error Scenarios

An example still citing the illustrative namespace for a production concept fails AC1. A property missing `temporal_kind` fails validation (AC2). An endorsement that changes one scheduled location's limit leaves the other locations' limits unchanged in the example snapshot (§107.2).

## Interaction Contract

Entry points: the existing semantic example, RDF, contract-conformance and test commands, run offline or against a test PostgreSQL database by a developer or CI. No production data, editable state or user-facing save. Results are recorded as run artifacts.

## Data Requirements

Example records and snapshots on production IRIs, expected results, RDF exports, conformance and coverage reports. Example file layout and digests follow the existing generators.

## Role-Based Visibility

No new principal or grant. Test principals use existing roles only. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic example and RDF results. Zero model calls. At least 80% changed executable-code coverage.

## Dependencies

S0001–S0006. The existing semantic example, RDF and contract-conformance gates.

## Out of Scope

Time-mention resolution, alignment and automated deciders (v0.2+, P-2); F0065 assessment execution; AGE projection (F0034); property, auto, umbrella and workers' compensation cases beyond their GL rows.

## Questions & Assumptions

No open business-rule question. PM assumption A10 is in the [PRD](PRD.md#risks--assumptions). Which product and program name kinds exist is a Phase B vocabulary decision.

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run.
- [x] Recorded case log, RDF isomorphism and entailment output, conformance, full-suite and coverage reports.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Implementation Evidence

Completed 2026-12-12 in feature run `2026-12-11-b713d54f`. All story ACs have observed proof in `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/test-execution-report.md`; required role provenance is in STATUS.md and the run signoff ledger.
