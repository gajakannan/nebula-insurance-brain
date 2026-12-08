# F0010-S0002 — Separate endorsement supersession from erroneous-extraction correction

**Story ID:** F0010-S0002
**Feature:** F0010 — Change/retraction semantics
**Title:** Separate endorsement supersession from erroneous-extraction correction
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** GL underwriter (Priya)
**I want** a legitimate endorsement change and a bad-extraction correction to look different in the record
**So that** I can trust that a $2M limit later raised to $5M was true for its period, while a mis-extracted $2M never was.

## Context & Background

Master blueprint §16: prior $2M, new $5M by endorsement is `SUPERSEDED`; prior $2M retracted as an erroneous extraction is a different audit event. EX-GL-001 supplies the continuing synthetic case. F0019 and F0025 later automate endorsements and depend on this distinction.

## Acceptance Criteria

- [x] **AC1:** A commit with reason `superseded` records that the predecessor was true for the part of valid time it covered and ended because a later source changed it. Reads at a valid time inside the predecessor's range and a recorded time before the commit still return the predecessor.
- [x] **AC2:** A commit with reason `corrected` records that the predecessor value was wrong for the range the correction covers. Its change row carries `corrected`, links predecessor to successor, and is distinguishable in a change-history query from `superseded` with no inference from values or dates.
- [x] **AC3:** `superseded` requires dated positive evidence for the successor under the shipped F0008 start-anchoring rules; this feature adds no new date rule and does not weaken `succession_start_unanchored`.
- [x] **AC4:** `corrected` and `retracted` require a verified review decision reference by a principal with existing reviewer authority. A `corrected` proposal without one is refused with a stable reason code and writes nothing.
- [x] **AC5:** The same predecessor/successor values committed once as `superseded` and once as `corrected` yield two different change rows, two different audit outcomes and two different EX-GL-001 explanations. A test proves the difference from stored rows alone.
- [x] **AC6:** An end revision (same answer, start bound, start basis and attestation start; only the end differs) is neither a succession nor a correction and does not need either reason. Committing it never produces `corrected` or `retracted` by inference.
- [x] **AC7:** A retroactive `superseded` that splits a prior version keeps the server-assigned `split` remainder rows (F0008) and never relabels them with the caller's reason.

## Edge Cases & Error Scenarios

Concurrent supersede and correct of the same predecessor: one commits, the other returns the shipped `stale_version` 409 with no rows. A correction whose evidence the principal cannot read returns the non-disclosing 404.

## Interaction Contract

N/A — internal service boundary. Entry is the existing canonical commit operation invoked by an authorized service or reviewer path; no new screen. Orchestration from review decision to commit belongs to F0018. Completion is a persisted change row with the expected reason, proven by a fresh-session query.

## Data Requirements

Proposal reason, predecessor/successor version identity and values, review decision reference, evidence references, resulting change rows and audit outcomes.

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

- [x] Every AC above has concrete observed proof in the later feature run: EX-GL-001 endorsement versus erroneous-extraction fixtures on PostgreSQL, fresh-session change-row queries, bitemporal reads before and after commit, concurrent-writer race.
- [x] Error scenarios, permission checks and audit/persistence expectations pass.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Review Provenance

Feature run `2026-11-30-119eb5ab`: all five required roles signed (see [STATUS.md](STATUS.md) and the signoff ledger in the archived run evidence). Observed proof is listed in `test-plan.md` of that run.

## Remediation verification — 2026-12-07

Independent audit `2026-12-07-bd6422fb` is addressed by run `2026-12-07-f3dec3e8`. Fresh results and required role reviews are linked from STATUS.md; implementation and independent reviews pass, and the operator explicitly approved closeout and ADR-0083 on 2026-12-07. S0005 now emits versioned history result v2 with durable original-actor attribution and explicit incomplete legacy metadata; released v1 stays unchanged. S0003 Rule R copying covers corrected missing answers; all F0010 tests and original regressions run with the final source. This note preserves the original implementation/signoff history above.
