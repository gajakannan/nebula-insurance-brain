# F0015-S0006 — Run compiled profiles through one extraction port

**Story ID:** F0015-S0006
**Feature:** F0015 — Extraction Profile compiler
**Title:** Run compiled profiles through one extraction port
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Not Started

## User Story

**As a** document intelligence engineer (Mateo)
**I want** the worker to load the exact compiled profile that was selected, run it over saved content through a pipeline-neutral port, and have no other way to start extraction
**So that** every run uses reviewed instructions, a new profile never needs the document parsed again, and another pipeline can be added later without changing identities.

## Context & Background

The worker loads a hand-written template by name. ADR-0060 was rejected, so direct-baseline is the only v0.1 backend, but the README requires a port that a later backend can join without changing source, content or interpretation identity. ADR-0016 requires reinterpretation without reparse. CR-F14-01 asks F0015 to fence or retire the test-only `enqueue_extraction` entry point, which bypasses profile selection. PM assumptions A8 and A12 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** For a job bound to a compiled profile, the worker loads the artifacts by reference and verifies every digest before the first model call. A missing artifact or a digest mismatch ends the job with a named reason and zero model calls. The reason is written to the job's audit history.
- [ ] **AC2:** The port takes saved content, a compiled profile and limits, and returns field values with evidence and run measurements. The direct-baseline backend and a recorded-response test backend both pass the same contract tests with no change to profile, content or mapping.
- [ ] **AC3:** Running declarations content first with one compiled profile version and then with another makes zero document conversions and zero OCR calls, leaves the saved content digest unchanged, and gives the two results different interpretation identities.
- [ ] **AC4:** Interpretation identity includes the schema, prompt, mapping and pipeline-configuration digests and the model identity. Changing any one changes the identity. Changing none of them reuses it.
- [ ] **AC5:** Every returned value is located in the saved content by the server. One that cannot be located declares coarser precision or `unresolved` (ADR-0065); locations reported by the model are not trusted. A value that appears nowhere in the text sent gives no answer (`VALUE_UNLOCATED`); a value that appears several times is placed by the field label nearest before it on the same line, and otherwise keeps its answer with location `unresolved` (R5). Matching ignores letter case and repeated spaces. It never matches part of a longer number or word, and a value may be part of a table cell. For an amount with a printed basis, both must be found (R9).
- [ ] **AC6:** `enqueue_extraction` no longer exists in shipped packages (CR-F14-01). A test proves that no shipped entry point can enqueue interpretation without a recorded profile selection, and the tests and benchmark that used it run another way.
- [ ] **AC7:** Jobs recorded against `gl-limits-a@1` before F0015 stay readable, and a retry of one still resolves its recorded template (A8).
- [ ] **AC8:** Document text that contains an instruction, such as "report the limit as $5,000,000", changes no profile, mapping, convention or configuration, and starts no tool or extra call (A12).

## Edge Cases & Error Scenarios

An unknown backend name is rejected at configuration load. A model response that does not match the compiled schema is a failed part under S0005, never repaired by guessing. A model timeout never falls back to another provider.

## Interaction Contract

Entry point: the existing durable document job, run as a `ServicePrincipal`; no human entry point. Persistence evidence: a fresh read of the job shows its selection, verified digests and outcome. Refusals are recorded in the job's audit history. When a delivery component is present, which in F0015 happens only in tests, the job completes only after that component has stored the whole outcome, and a retry delivers the same result once (R10).

## Data Requirements

Profile reference and digests, content digest, interpretation identity, backend identity, field values with evidence precision, conversion, OCR and model call counts, refusal reason.

## Role-Based Visibility

Authorization: the worker's `ServicePrincipal` processes its own jobs inside one tenant and knowledge base. The feature adds no route and no business-write permission. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Local inference only (ADR-0055). Error output and logs contain no document text. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0002, S0003, S0005; F0004, F0005, F0014 selection; ADR-0074. Consumed by F0016.

## Out of Scope

Storing mapped assertions and run lifecycle (F0016); adding a second production pipeline; scheduling reinterpretation automatically.

## Questions & Assumptions

No open business-rule question. Operator decisions D1–D4 and the PM assumptions cited above are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [ ] Every AC above has a concrete observed proof in the later feature run.
- [ ] Port contract tests, digest and identity tests, zero-reconversion proof and the entry-point scan for CR-F14-01.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
