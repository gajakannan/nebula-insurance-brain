# F0010-S0005 — Read change history under current authority

**Story ID:** F0010-S0005
**Feature:** F0010 — Change/retraction semantics
**Title:** Read change history under current authority
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** persistence engineer (Ingrid)
**I want** the ordered change history of a slot with each reason and its evidence
**So that** a consumer can explain why a value ended without guessing from values or dates, and sees nothing it may not read.

## Context & Background

F0009 already traverses `canonical_fact_change` for lineage. F0010 gives the reasons meaning and adds retraction rows; the reader must surface them faithfully. New public history routes belong to F0020.

## Acceptance Criteria

- [x] **AC1:** For a slot or exact version, the authorized internal reader returns its change rows in deterministic order, each with reason, predecessor/successor identities, recorded time, actor kind and decision/evidence references. It lists `retracted` and `corrected` rows distinctly from `superseded` and `split`.
- [x] **AC2:** A retraction row exposes the retracted value's version identity but no value content unless the caller can read that version's evidence under current grants.
- [x] **AC3:** Historical rows with a null or legacy reason are returned as `unspecified` with a completeness note, not relabelled and not omitted.
- [x] **AC4:** Every evidence and review reference in the result is authorized under current grants. If any required reference is inaccessible the whole read returns the same non-disclosing not found as an unknown slot (consistent with F0009-S0004).
- [x] **AC5:** A read at a recorded time before a retraction does not list the retraction row. A read at or after it does. Neither read changes any canonical, domain or learning row.
- [x] **AC6:** The reader performs zero canonical, domain and learning writes, zero parses and zero model calls, and adds no HTTP route. Authorized reads and denials keep their existing AuthX audit effects (one durable decision record per authorized resource, committed with the read); that audit is mandatory and is excluded from the zero-write counters, which name the tables they cover (fact slot, version, change, commit, outbox, assertion, review, learning reservation). An audit-write failure refuses the read without disclosure. Existing HTTP envelopes are unchanged; F0020 owns exposure.

## Edge Cases & Error Scenarios

Slot with no changes returns an explicit empty history. A traversal cycle or limit hit returns a non-complete result, never complete.

## Interaction Contract

N/A — read-only story. Entry is the authorized internal reader; completion is a returned, current-authorized result or a non-disclosing refusal.

## Data Requirements

Change rows, reason, versions, recorded coordinates, review/evidence references, completeness status.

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

- [x] Every AC above has concrete observed proof in the later feature run: PostgreSQL fixtures with expected change history, revoked-source and cross-tenant negatives, coordinate reads, zero-write counters.
- [x] Error scenarios, permission checks and audit/persistence expectations pass.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Review Provenance

Feature run `2026-11-30-119eb5ab`: all five required roles signed (see [STATUS.md](STATUS.md) and the signoff ledger in the archived run evidence). Observed proof is listed in `test-plan.md` of that run.

## Remediation verification — 2026-12-07

Independent audit `2026-12-07-bd6422fb` is addressed by run `2026-12-07-f3dec3e8`. Fresh results and required role reviews are linked from STATUS.md; implementation and independent reviews pass, and the operator explicitly approved closeout and ADR-0083 on 2026-12-07. S0005 now emits versioned history result v2 with durable original-actor attribution and explicit incomplete legacy metadata; released v1 stays unchanged. S0003 Rule R copying covers corrected missing answers; all F0010 tests and original regressions run with the final source. This note preserves the original implementation/signoff history above.
