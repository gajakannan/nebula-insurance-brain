# F0010-S0001 — Define governed change reasons

**Story ID:** F0010-S0001
**Feature:** F0010 — Change/retraction semantics
**Title:** Define governed change reasons
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** persistence engineer (Ingrid)
**I want** a single, documented meaning and eligibility rule for every change reason
**So that** a closed fact version always records why it ended, in terms that cannot be confused with another reason.

## Context & Background

Master blueprint §16 and ADR-0009 name seven reasons. F0008 stores them (`superseded`, `corrected`, `retracted`, `expired`, `invalidated`, `merged`, `split`) but defers their meaning to F0010 (ADR-0078 consequences). Today only `split` (server-assigned) and the `superseded` default are exercised.

## Acceptance Criteria

- [x] **AC1:** Every one of the seven stored reasons, including the reserved `expired`, `invalidated` and `merged`, has one written definition, one worked example and one boundary case in the glossary and examples register, and the definitions are mutually exclusive: for each ordered pair of reasons a documented rule says which situation selects which.
- [x] **AC2:** `split` is assigned only by the commit service when it writes a remainder. A proposal that supplies `split` is refused with a stable reason code and writes no row, audit entry or outbox event.
- [x] **AC3:** In v0.1 a caller-supplied `superseded`, `corrected` or `retracted` is accepted when its eligibility rule (S0002, S0003) holds. A caller-supplied `expired`, `invalidated` or `merged` is refused with a stable reason code naming the owning future feature (F0056 invalidation, F0027 resolution merges) and writes nothing. The values stay in the vocabulary.
- [x] **AC4:** A proposal that closes a current version and omits the reason keeps the shipped default `superseded`, but only when the proposal is a succession. A proposal that would end a version without a successor, or that targets a `PRESENT`-to-missing change (S0003), must name its reason explicitly; omission is refused.
- [x] **AC5:** Adding, renaming or removing a reason value requires a superseding ADR. A contract test fails if the persisted enum, the commit request schema and the domain enum disagree.
- [x] **AC6:** Each refusal is audited through the existing durable decision with `operation_outcome = failed` and returns its stable reason code. Refusals write no fact, change, commit, audit-of-success or outbox row.
- [x] **AC7:** Reason selection is determined by the review decision action, so `corrected` and `retracted` can never label the same reviewed outcome. A `retracted` commit requires a `REJECT` decision (the reviewer rejected the value and no replacement assertion exists); a `corrected` commit requires a `CORRECT` decision (the decision produced a corrected assertion that the successor answers). A decision whose action does not match the reason is refused with `change_reason_decision_mismatch` and writes nothing. `corrected` from `PRESENT` to `NOT_STATED`/`NOT_FOUND` stays permitted (PRD A1) when the `CORRECT` decision's corrected assertion states that missing answer.

## Edge Cases & Error Scenarios

An unknown reason string is rejected by schema before the service runs. A legacy row with a null reason stays readable and is reported as unspecified, never relabelled.

## Interaction Contract

N/A — vocabulary and validation story at the existing internal commit boundary. No screen or editable user state.

## Data Requirements

Reason enum, eligibility table (reason × caller kind × review-decision requirement × predecessor/successor state), refusal reason codes. Physical storage and contract shapes are Phase B.

Required fields and referential constraints are enforced before effects. Every committed change has a durable audit event and timeline entry (commit decision, change row and outbox event). Refusals write no fact, change, commit or outbox row and expose no protected content.

## Role-Based Visibility

Use the [PRD role matrix](PRD.md#role-based-access). Commit authority is the existing explicit `fact_slot:commit` grant; a correction or retraction additionally needs a verified review decision made under existing reviewer authority. Reads need current scoped read authority on the slot and every linked evidence source. Unverified, nonmember, cross-tenant/KB and external broker/MGA callers obtain no access. No new role, grant or deployable is introduced; engineering personas confer no runtime role.

## Non-Functional Expectations

Zero unauthorized payload disclosure and zero partial mutation. At least 80% changed executable-code coverage in the later feature run. PostgreSQL proves durable behavior and concurrency where applicable. No unmeasured latency target is asserted.

## Dependencies

F0008 (versions, change rows, guards, D8), F0009 (lineage reader), F0011 (contracts), existing F0002 authority. S0001 defines the vocabulary every other story uses.

## Out of Scope

New public history/retraction routes (F0020), review UI (F0022/F0023), review-to-commit orchestration, source authority and tombstones (F0018), deletion/restore proof (F0026), derived-result invalidation (F0056), resolution merges (F0027), automatic endorsement supersession (F0019).

## Questions & Assumptions

No open business-rule question is introduced beyond the PRD assumptions A1–A5, which the operator reviews at Phase A approval. Storage, contracts and guard wording are Phase B decisions.

## Definition of Done

- [x] Every AC above has concrete observed proof in the later feature run: Table-driven reason × situation matrix over PostgreSQL, refusal fixtures with zero-row assertions, three-way enum agreement test, glossary and example validation.
- [x] Error scenarios, permission checks and audit/persistence expectations pass.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Review Provenance

Feature run `2026-11-30-119eb5ab`: all five required roles signed (see [STATUS.md](STATUS.md) and the signoff ledger in the archived run evidence). Observed proof is listed in `test-plan.md` of that run.

## Remediation verification — 2026-12-07

Independent audit `2026-12-07-bd6422fb` is addressed by run `2026-12-07-f3dec3e8`. Fresh results and required role reviews are linked from STATUS.md; implementation and independent reviews pass, and the operator explicitly approved closeout and ADR-0083 on 2026-12-07. S0005 now emits versioned history result v2 with durable original-actor attribution and explicit incomplete legacy metadata; released v1 stays unchanged. S0003 Rule R copying covers corrected missing answers; all F0010 tests and original regressions run with the final source. This note preserves the original implementation/signoff history above.
