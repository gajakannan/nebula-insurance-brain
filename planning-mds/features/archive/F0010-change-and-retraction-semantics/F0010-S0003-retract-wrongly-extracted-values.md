# F0010-S0003 — Retract wrongly extracted values without rewriting history

**Story ID:** F0010-S0003
**Feature:** F0010 — Change/retraction semantics
**Title:** Retract wrongly extracted values without rewriting history
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** business reviewer (Rosa)
**I want** a wrongly extracted canonical value to be retracted on review evidence
**So that** downstream answers stop treating it as a current fact, while the record still shows it was once believed and why it was withdrawn.

## Context & Background

BLUEPRINT.md records the open decision (opened 2026-11-21, owner F0010 G1): ADR-0078 D8 refuses `PRESENT` to `NOT_STATED`/`NOT_FOUND`, which blocks a reviewed retraction. The recommended resolution is option A: keep the guard for `superseded`; permit the transition for reviewed `corrected`/`retracted` commits that replace the same valid range. Rejected: closing with no successor (false `NOT_PROCESSED`) and `EXPLICIT_NEGATIVE` (fabricates a source statement). Phase A adopts option A as the requirement for operator confirmation at G3.

## Acceptance Criteria

- [x] **AC1:** A reviewed `retracted` commit replaces a current `PRESENT` version, over exactly that version's valid range, with a version whose information state is `NOT_STATED` or `NOT_FOUND`. The change is recorded-time only: the valid range is unchanged.
- [x] **AC2:** The retracted predecessor is closed in recorded time only. A read at recorded time before the retraction returns the original value; a read at the same valid time at or after the retraction returns the retracted state, not the old value and not `NOT_PROCESSED`.
- [x] **AC3:** Retraction is refused with a stable reason code when any condition fails: reason not `corrected`/`retracted`, no review decision reference, reviewer authority absent, successor range differs from the predecessor's, or the predecessor is not `PRESENT`. Each refusal writes no row.
- [x] **AC4:** A `superseded` commit from `PRESENT` to `NOT_STATED`/`NOT_FOUND` stays refused with `state_supersession_refused`. A silent later document cannot erase a known value.
- [x] **AC5:** The retraction never uses `EXPLICIT_NEGATIVE` and never fabricates a source statement. Its change row records `retracted`, the review decision and the withdrawn evidence identities, and cites no new positive evidence.
- [x] **AC6:** Every reason × predecessor-state × successor-state combination has an automated test asserting accept or refuse and the exact reason code. The Architect records the amended guard as an ADR-0078 D8 amendment before implementation.
- [x] **AC7:** A retraction of a version that already has remainders or successors retracts only the named version. Dependent derived results are not invalidated here; the retraction records the affected version identities so F0056 can invalidate later.
- [x] **AC8:** Exactly one commit, change row, audit event and outbox event is written per retraction, atomically. A replay with the same idempotency identity returns the original result and writes nothing new.
- [x] **AC9:** A reviewed `corrected` or `retracted` commit also works on a current `PRESENT` ETERNAL version (valid time `(,)`, NULL bound columns). The change is recorded-time only, valid time stays `(,)`, and the reason, decision-action and state rules of S0001/S0003 apply identically. Without a reviewed reason an ETERNAL proposal with a changed answer is still refused `eternal_conflict`. The reason policy runs before temporal-kind dispatch, so no kind bypasses it; refusal precedence is kind-shape, then reason/decision, then state/range, with a test for each kind (STATE, EVENT, ETERNAL).
- [x] **AC10:** A retraction successor carries copied attestation dates but no positive evidence. Every read that can disclose those dates — the ordinary fact GET, the validity-unknown read and the commit response — authorizes the source documents behind them by following the retraction link to the predecessor's evidence in the same unit of work. If the principal cannot read any of them (for example the original source was revoked while the slot grant remains) the whole read returns the existing non-disclosing 404 and discloses no copied date.

## Edge Cases & Error Scenarios

Retracting an already retracted version, a `MULTI` member slot (independent per member), a version whose evidence source is now revoked (non-disclosing 404), and a retraction racing a supersession of the same slot (one wins, the other gets `stale_version`).

## Interaction Contract

Entry: the existing canonical commit operation, called with `change_reason = retracted` by the F0018 review-to-commit path (no UI in this feature). Editable state: only a current `PRESENT` version of a slot the principal may commit. Save result: a new recorded-time version plus change row, proven by a fresh-session read. Audit: durable commit decision and outbox event. Read-only/terminal: closed, already retracted or non-`PRESENT` versions. Validation failure: stable reason code, no write.

## Data Requirements

Predecessor version, successor state and unchanged valid range, review decision reference, retracted evidence identities, reason, resulting version/change/commit/audit/outbox rows.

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

- [x] Every AC above has concrete observed proof in the later feature run: PostgreSQL reason × state matrix, bitemporal reads at four coordinates (before/after recorded time, inside/after valid range), guard negatives, atomic rollback injection, concurrent race, replay.
- [x] Error scenarios, permission checks and audit/persistence expectations pass.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Review Provenance

Feature run `2026-11-30-119eb5ab`: all five required roles signed (see [STATUS.md](STATUS.md) and the signoff ledger in the archived run evidence). Observed proof is listed in `test-plan.md` of that run.

## Remediation verification — 2026-12-07

Independent audit `2026-12-07-bd6422fb` is addressed by run `2026-12-07-f3dec3e8`. Fresh results and required role reviews are linked from STATUS.md; implementation and independent reviews pass, and the operator explicitly approved closeout and ADR-0083 on 2026-12-07. S0005 now emits versioned history result v2 with durable original-actor attribution and explicit incomplete legacy metadata; released v1 stays unchanged. S0003 Rule R copying covers corrected missing answers; all F0010 tests and original regressions run with the final source. This note preserves the original implementation/signoff history above.
