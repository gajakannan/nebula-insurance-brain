# F0010 — Change/retraction semantics

**Feature ID:** F0010
**Feature Name:** Change/retraction semantics
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done / Archived; remediation `2026-12-07-f3dec3e8` approved 2026-12-07; ADR-0083 Accepted. Original planning history: Phase A and B approved 2026-11-29 in run `2026-11-29-010bdb00`; plan-review `2026-11-29-af9f9bb4` was CONDITIONALLY READY (5 High); rework run `2026-11-29-e0dafb48` (A+B) approved 2026-11-29 (`approve-phase-a`, `approve-phase-b`); second plan-review `2026-11-29-ef72e359` (3 High) repaired in Phase B rework run `2026-11-29-ca0d0b42`, approved 2026-11-29 (`approve-phase-b`); implemented in feature run `2026-11-30-119eb5ab` (Done 2026-11-30)
**Plan Run:** `2026-11-29-ca0d0b42` (Phase B rework; earlier `2026-11-29-e0dafb48`, original `2026-11-29-010bdb00`)

## Feature Statement

**As a** business reviewer and persistence engineer
**I want** every ended canonical fact to record why it ended, with a legitimate endorsement kept distinct from a bad-extraction correction or retraction
**So that** history can be trusted, retractions are possible without erasing the record, and later endorsement automation builds on unambiguous semantics.

## Business Objective

- Goal: deliver the change semantics of master blueprint §16 and ADR-0009 over the shipped bitemporal kernel, and the four-event lifecycle vocabulary of ADR-0043 rule 2.
- Baseline: F0008 stores seven change reasons but gives them no meaning, and its ADR-0078 D8 guard refuses a reviewed retraction (BLUEPRINT.md, opened 2026-11-21). No caller commits retractions yet.
- Target: all 42 ACs across six stories have observed runtime proof; zero history rewrites, zero silent erasure of a known value by a later document, zero unauthorized disclosures.

## Problem Statement

Today a closed version can say `superseded` whether a real endorsement changed the limit or an extraction was simply wrong. A wrongly extracted value cannot be retracted without fabricating an `EXPLICIT_NEGATIVE` or leaving a false `NOT_PROCESSED`. Withdrawal of a source, retraction of a fact, revocation of access and deletion of data are not yet separate concepts, so later features could model one as another.

## Scope & Boundaries

**In Scope (MVP):**

1. A governed reason vocabulary: one definition, example and eligibility rule per stored reason; server-assigned `split`; `superseded`/`corrected`/`retracted` activated; `expired`/`invalidated`/`merged` defined but refused until their owning features.
2. Distinct recording of endorsement supersession versus extraction correction/retraction at the existing commit boundary (EX-GL-001).
3. Reviewed retraction of a `PRESENT` value to `NOT_STATED`/`NOT_FOUND` over the same valid range (recorded-time only), via a reason-aware amendment of the ADR-0078 D8 guard, applying to STATE, EVENT and ETERNAL versions alike (F0012 handoff, ADR-0081).
4. A versioned four-event lifecycle vocabulary (source withdrawal, canonical retraction, access revocation, authorized deletion) with an effects matrix and F0011 schemas. Definitions only, except canonical retraction.
5. An internal change-history reader under current authority.
6. Additive migration/contract delivery with PostgreSQL proof and at least 80% changed-code coverage.

**Out of Scope / Future owners:**

- F0018: review-to-commit orchestration, source-authority policy, recording of deletion/revocation with tombstones, RLS. F0026: deletion and restore drill.
- F0019/F0025: automatic endorsement supersession. F0020: new history/retraction HTTP routes. F0022/F0023: any review or display UI.
- F0056: invalidation of derived results after a retraction. F0027/F0028: resolution merges and conflict handling that will use `merged`/`invalidated`.
- New roles, grants, deployables, external broker/MGA access, model calls, learning behavior, and retention schedules or legal holds.

## Personas

See [personas.md](personas.md). Rosa (reviewer) decides retractions; Ingrid (persistence engineer) needs unambiguous reasons; Priya (GL underwriter) relies on endorsement history; Noor (security administrator) owns the four-event distinction. All are existing personas; none creates an access role.

## Acceptance Criteria Overview

- Seven reasons, each with one meaning and eligibility rule; `split` server-only; refusals are stable, audited and write nothing (S0001).
- Supersession and correction yield different stored rows, audit outcomes and explanations from the same values (S0002).
- Reviewed retraction keeps the original readable at earlier recorded times, never uses `EXPLICIT_NEGATIVE`, and keeps the `superseded` guard (S0003).
- Four lifecycle events stay distinct; only canonical retraction changes versions here (S0004).
- A change-history reader returns reasons faithfully under current authority and non-disclosing refusal (S0005).
- Additive, reversible, contract-checked delivery with PostgreSQL and coverage proof (S0006).

The [acceptance checklist](acceptance-criteria-checklist.md) indexes every AC and its required proof.

## UX / Screens

No new or materially changed screen. Retraction is invoked at the existing internal commit boundary by the F0018 review-to-commit path; F0022/F0023 own any reviewer UI.

## Screen Layouts (ASCII)

No UI — this feature defines internal commit semantics, a lifecycle vocabulary and an internal reader. No screen, zone or editing flow is introduced, so Desktop/narrow layouts do not apply.

## Data Requirements

- Slot and exact version identity with tenant/KB ownership; predecessor and successor versions; valid and recorded coordinates.
- Reason (seven values), eligibility inputs (information states, review decision reference, reviewer authority), refusal reason codes.
- Change rows (reason, endpoints, actor, time), withdrawn-evidence identities for a retraction, commit/audit/outbox rows.
- Four-event vocabulary: type, trigger, initiator, per-event effects.

Physical storage, guard wording, schemas and migrations are Phase B decisions. F0011 schema delivery applies to every new or changed payload.

## Role-Based Access

| Principal / existing role | Read change history | Commit `superseded` | Commit `corrected`/`retracted` |
|---|---|---|---|
| TenantMember | Only with current scoped read authority on the slot and every linked source | No commit grant | No |
| Reviewer | Same read requirements | No commit grant by review authority alone | Supplies the verified review decision; does not commit |
| ServicePrincipal | Explicit scoped read grants only | Existing explicit `fact_slot:commit` grant only | Existing `fact_slot:commit` grant plus a verified review decision reference |
| Unverified, nonmember, cross-tenant/KB, external broker/MGA | None | None | None |

Any inaccessible required resource refuses the whole read non-disclosingly. Historical coordinates never restore revoked access.

## Success Criteria

All 42 ACs pass with observed evidence. At least 80% changed executable-code coverage. PostgreSQL proves atomic rollback, the retraction race and migration round trip. Latency is measured during implementation; this PRD invents no service-level budget.

## Risks & Assumptions

- **A1 — retraction representation (operator decision at G3):** adopt option A from BLUEPRINT.md: keep the D8 guard for `superseded`; permit `PRESENT` to `NOT_STATED`/`NOT_FOUND` only for reviewed `corrected`/`retracted` commits that replace the same valid range. Rejected: closing with no successor and using `EXPLICIT_NEGATIVE`. The Architect records an ADR-0078 D8 amendment. **Rework (plan-review H-PM2, operator confirmed A1 unchanged):** the reason is selected by the review decision action — `REJECT` gives `retracted` (no replacement), `CORRECT` gives `corrected` (a corrected assertion supplies the answer); a mismatch is refused. **Rework (BC-01, operator decision):** the same rules apply to current `PRESENT` ETERNAL versions, preserving valid time `(,)`.
- **A2 — reason activation:** `superseded`, `corrected`, `retracted` are active; `split` is server-only; `expired`, `invalidated`, `merged` are vocabulary-only and refused at commit until F0056/F0027. This is a conservative reading because no blueprint text defines their triggers; the operator may widen it.
- **A3 — default reason:** a succession with no reason keeps the shipped default `superseded`; retraction/correction/end-without-successor must name their reason.
- **A4 — four events:** F0010 defines vocabulary and effects only. Withdrawal never retracts canonical facts automatically; revocation never changes versions; deletion is never a retraction. ADR-0043 remains Proposed until F0026.
- **A5 — retraction scope:** retracts the named version only; dependent derived results are identified but not invalidated (F0056).
- No invented insurance business rule: reasons and events trace to §16, §110.3, ADR-0009, ADR-0043 and ADR-0078.
- The application database role is elevated (F0018 handoff); authority tests cannot rely on future RLS.

## Dependencies

Direct: [F0008](../../archive/F0008-bitemporal-canonical-facts/README.md), [F0009](../../archive/F0009-provenance-and-human-correction-lineage/README.md). Technical carry-ins: shipped [F0011](../../archive/F0011-json-schema-contract-system/README.md) and F0012. Future consumers F0018, F0019, F0020, F0025, F0026, F0056 do not become delivery prerequisites. Dependency evidence and audit-pending notes are in the run's [artifact trace](../../../operations/evidence/runs/2026-11-29-010bdb00/artifact-trace.md).

## Related Stories

| Story | Outcome | ACs |
|---|---|---|
| [F0010-S0001](F0010-S0001-define-governed-change-reasons.md) | Define governed change reasons | 7 |
| [F0010-S0002](F0010-S0002-separate-endorsement-supersession-from-correction.md) | Separate endorsement supersession from erroneous-extraction correction | 7 |
| [F0010-S0003](F0010-S0003-retract-wrongly-extracted-values.md) | Retract wrongly extracted values without rewriting history | 10 |
| [F0010-S0004](F0010-S0004-keep-lifecycle-events-distinct.md) | Keep source withdrawal, retraction, revocation and deletion distinct | 6 |
| [F0010-S0005](F0010-S0005-read-change-history-under-current-authority.md) | Read change history under current authority | 6 |
| [F0010-S0006](F0010-S0006-prove-compatible-change-semantics-delivery.md) | Prove compatible change-semantics delivery | 6 |

## Rollout & Enablement

No implementation or rollout is authorized by this planning checkpoint. The Architect authors the assembly plan, ADR-0078 D8 amendment, contracts and KG bindings in Phase B. A separate plan-review precedes the feature action.

## Sources

[BLUEPRINT](../../../BLUEPRINT.md) §0–4 and the retraction-guard note; [master blueprint](../../../architecture/master-blueprint.md) §§16, 76, 95, 106.3, 110.3; [ADR-0009](../../../architecture/decisions/ADR-0009-explicit-change-semantics.md), [ADR-0043](../../../architecture/decisions/ADR-0043-retention-and-revocation-lifecycle.md), [ADR-0077](../../../architecture/decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md), [ADR-0078](../../../architecture/decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md). These define system behavior; no external insurance/regulatory authority is asserted.
