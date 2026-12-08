# F0010-S0006 — Prove compatible change-semantics delivery

**Story ID:** F0010-S0006
**Feature:** F0010 — Change/retraction semantics
**Title:** Prove compatible change-semantics delivery
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** persistence engineer (Ingrid)
**I want** change semantics delivered additively over the shipped F0008/F0009 data
**So that** existing facts, commits and lineage reads behave identically unless a retraction or correction is committed.

## Context & Background

F0008 close-only immutability, F0009 lineage tables and F0011 contract delivery are shipped. This story proves the additive migration, contract and regression boundary for F0010.

## Acceptance Criteria

- [x] **AC1:** Any migration is additive and reversible: the pilot, F0007, F0008 and F0009 snapshot is byte-identical after upgrade, downgrade and upgrade, and a downgrade that would orphan retraction rows is refused with a count and a limited id list.
- [x] **AC2:** Every new or changed payload (reason eligibility, refusal codes, event-type payloads, history result) is a F0011 schema with positive and negative fixtures and an explicit consumer inventory. The three-way enum agreement test (S0001 AC5) runs in CI.
- [x] **AC3:** All existing F0008 temporal, F0007 envelope and F0009 provenance tests pass unchanged except where this feature intentionally amends the D8 guard, and each amended assertion is listed with its reason.
- [x] **AC4:** The ADR-0078 D8 amendment, glossary definitions and examples register entries for each reason and event are published and validated before the feature closes.
- [x] **AC5:** Changed executable code has at least 80% coverage. PostgreSQL proves atomic rollback, the retraction race and the migration. No latency target is asserted until measured.
- [x] **AC6:** No role, grant, route, UI, model call, extraction producer or learning/derivation-invalidation behavior is introduced.

## Edge Cases & Error Scenarios

A concurrent migration from another feature: the identifier is rebased at feature G0. A fixture with legacy null-reason rows survives round trip.

## Interaction Contract

N/A — delivery and proof story.

## Data Requirements

Migration scripts and snapshots, contract inventory, regression suites, coverage report.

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

- [x] Every AC above has concrete observed proof in the later feature run: Snapshot comparison, downgrade-refusal fixture, contract conformance run, coverage report, PostgreSQL 18 runs.
- [x] Error scenarios, permission checks and audit/persistence expectations pass.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Review Provenance

Feature run `2026-11-30-119eb5ab`: all five required roles signed (see [STATUS.md](STATUS.md) and the signoff ledger in the archived run evidence). Observed proof is listed in `test-plan.md` of that run.

## Remediation verification — 2026-12-07

Independent audit `2026-12-07-bd6422fb` is addressed by run `2026-12-07-f3dec3e8`. Fresh results and required role reviews are linked from STATUS.md; implementation and independent reviews pass, and the operator explicitly approved closeout and ADR-0083 on 2026-12-07. S0005 now emits versioned history result v2 with durable original-actor attribution and explicit incomplete legacy metadata; released v1 stays unchanged. S0003 Rule R copying covers corrected missing answers; all F0010 tests and original regressions run with the final source. This note preserves the original implementation/signoff history above.
