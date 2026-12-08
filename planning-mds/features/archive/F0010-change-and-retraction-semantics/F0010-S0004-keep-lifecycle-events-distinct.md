# F0010-S0004 — Keep source withdrawal, retraction, revocation and deletion distinct

**Story ID:** F0010-S0004
**Feature:** F0010 — Change/retraction semantics
**Title:** Keep source withdrawal, retraction, revocation and deletion distinct
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** security administrator (Noor)
**I want** the four lifecycle events to have separate definitions and separate effects
**So that** withdrawing a source, retracting a fact, revoking access and deleting data are never recorded or enforced as one another.

## Context & Background

ADR-0043 rule 2 and master blueprint §110.3: source withdrawal, canonical retraction, access revocation and authorized deletion are separate event types. F0010 defines the types; F0018 records deletion and revocation with tombstones; F0026 proves deletion and restore. ADR-0043 stays Proposed until F0026.

## Acceptance Criteria

- [x] **AC1:** A versioned event-type vocabulary names exactly four events and defines, for each, its trigger, who may initiate it, its effect on evidence, on canonical versions, on derived results and on reads. Effects are documented in one matrix reviewed by the Security Reviewer.
- [x] **AC2:** Canonical retraction is the only one of the four that changes canonical fact versions in this feature, through S0003. The other three are definitions only; F0010 ships no withdrawal, revocation or deletion workflow.
- [x] **AC3:** Withdrawing a source does not retract canonical facts that cite it. It is recorded as a separate event that makes affected versions identifiable for review; whether they are retracted is a separate reviewed decision. A test shows zero version or change rows are created by recording a withdrawal.
- [x] **AC4:** Access revocation changes only current authority. No fact version is closed or changed, and historical coordinates never restore revoked access (ADR-0053). A test shows reads fail after revocation with no data change.
- [x] **AC5:** Authorized deletion is defined as removing or tombstoning content under ADR-0043 rule 3 and is never expressed as a retraction: a deletion cannot use `retracted`, and a retraction cannot leave evidence content deleted. The contract refuses either substitution with a stable reason code.
- [x] **AC6:** Each event type has a machine-checkable schema in the F0011 contract system so F0018 can record the event without redefining it. A conformance test rejects a payload whose declared type and fields disagree.

## Edge Cases & Error Scenarios

A retraction that cites a withdrawn source; a withdrawal of a source with no canonical dependants; revocation of the only reader of a retracted version; an event with an unknown type is rejected.

## Interaction Contract

N/A — definition and contract story. No screen, no operator action and no persistence write for withdrawal, revocation or deletion in this feature.

## Data Requirements

Event-type identifiers, trigger and initiator rules, per-event effect matrix, event payload schemas, cross-references to F0018/F0026 owners.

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

- [x] Every AC above has concrete observed proof in the later feature run: Matrix review, schema conformance fixtures, negative substitution tests, zero-row assertions for definition-only events, and a F0018/F0026 handoff table.
- [x] Error scenarios, permission checks and audit/persistence expectations pass.
- [x] Documentation and tracker state reflect observed results.
- [x] Required story-level review provenance is appended to STATUS.md in the feature action.

## Review Provenance

Feature run `2026-11-30-119eb5ab`: all five required roles signed (see [STATUS.md](STATUS.md) and the signoff ledger in the archived run evidence). Observed proof is listed in `test-plan.md` of that run.

## Remediation verification — 2026-12-07

Independent audit `2026-12-07-bd6422fb` is addressed by run `2026-12-07-f3dec3e8`. Fresh results and required role reviews are linked from STATUS.md; implementation and independent reviews pass, and the operator explicitly approved closeout and ADR-0083 on 2026-12-07. S0005 now emits versioned history result v2 with durable original-actor attribution and explicit incomplete legacy metadata; released v1 stays unchanged. S0003 Rule R copying covers corrected missing answers; all F0010 tests and original regressions run with the final source. This note preserves the original implementation/signoff history above.
