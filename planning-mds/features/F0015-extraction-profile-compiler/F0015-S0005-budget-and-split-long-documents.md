# F0015-S0005 — Budget and split long documents

**Story ID:** F0015-S0005
**Feature:** F0015 — Extraction Profile compiler
**Title:** Budget and split long documents
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Not Started

## User Story

**As a** document intelligence engineer (Mateo)
**I want** every model call sized before it is made, and a document that is too long read in several complete parts whose answers are combined by one fixed rule
**So that** no text is dropped without a record, and two parts that disagree never produce a silently chosen answer.

## Context & Background

The local model has a 4,096-token context. Today an oversized document is rejected before the call. The operator chose splitting for every document type (D3). ADR-0040 records a dense block where the general aggregate came back as a paraphrase that could not be located. PM assumptions A3, A4 and A5 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** Before each call, including a retry, the schema, prompt, input and reserved output tokens are counted with the tokenizer of the served model. A call that would exceed the context is never sent.
- [ ] **AC2:** A document that fits is read in one call. A longer document of any v0.1 type is split at block boundaries into parts that each fit, and a part of a table repeats the table's header row. Table rows are read as well as text (R4).
- [ ] **AC3:** The full plan is computed before the first call and recorded. Every input block is in at least one part, and the record shows which. If one block or table row cannot fit alone, the document is rejected with zero model calls and the reason `BLOCK_EXCEEDS_BUDGET` (A5). If the plan needs more than the accepted worker limits allow for one run (16 calls, 32,768 reserved tokens), it is rejected with zero model calls and the reason `PLAN_EXCEEDS_LIMITS` (R4).
- [ ] **AC4:** For a field with one answer, equal typed answers from several parts become one answer that keeps every evidence reference. Different answers become no answer, with the reason `PARTS_DISAGREE` and every candidate and its evidence kept (A3). No part wins by position, count or confidence.
- [ ] **AC5:** Forms-schedule rows from all parts are combined in document order. A form printed twice in the document stays twice, and rows are never merged because their location is unknown. Each returned row is matched, in order, to a printed line or table row that holds all its values. A row returned more often than it is printed gets no answer (`VALUE_UNLOCATED`). Text repeated only as context, such as a table header, never adds a row (R8).
- [ ] **AC6:** If any part fails, times out or is cut off by the output limit, the result is partial. Answers from completed parts are kept, and a field with no answer is reported as not processed, never as not stated (A4).
- [ ] **AC7:** The ADR-0040 dense-limit document is measured with the compiled declarations profile. The report states the returned value, its evidence precision and whether the aggregate was located; an unlocated value stays unresolved.

## Edge Cases & Error Scenarios

A document with no text blocks is rejected with a named reason and zero calls. Two parts where one says not stated and the other gives an answer produce that answer. Cancellation between parts stops further calls, and no partial result is reported as complete.

## Interaction Contract

Entry point: the extraction step of a document job. The plan, calls made and token counts are part of the extraction outcome that the port returns (R10). F0015 keeps them only in test and measurement evidence, and F0016 stores them; a retry of the same job computes the same plan. N/A separate audit event: the existing job history records the attempt.

## Data Requirements

Call plan (parts, block references, token counts, tokenizer identity), call outcomes, combination outcome per field, partial flag.

## Role-Based Visibility

Authorization: runs inside the worker for its own job and reads only that document's saved content. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

The plan is deterministic. The number of calls and their time are measured and reported; the accepted ADR-0074 limits bound the number of parts. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0002, S0004; F0004 content blocks; F0005 worker controls (ADR-0074). Consumed by S0006, S0007 and F0016.

## Out of Scope

Choosing relevant pages by search or embeddings; a larger model; asking a model to settle disagreements; parallel calls.

## Questions & Assumptions

No open business-rule question. Operator decisions D1–D4 and the PM assumptions cited above are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [ ] Every AC above has a concrete observed proof in the later feature run.
- [ ] Planner, combination, failure and dense-limit proofs.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
