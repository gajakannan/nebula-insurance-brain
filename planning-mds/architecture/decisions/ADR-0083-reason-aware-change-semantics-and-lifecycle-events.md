# ADR-0083: Reason-aware change semantics and lifecycle event vocabulary

## Status

- [ ] Proposed
- [x] Accepted
- [ ] Superseded
- [ ] Rejected

**Date:** 2026-11-29
**Owner:** Architect
**Accepted:** 2026-12-07 — operator reply “yes i approve” explicitly approved final remediation closeout and separate ADR acceptance; evidence: [operator approval](../../operations/evidence/runs/2026-12-07-f3dec3e8/operator-approval.md).
**Plan run:** 2026-11-29-010bdb00; rework 2026-11-29-e0dafb48; second rework 2026-11-29-ca0d0b42 (plan-review 2026-11-29-ef72e359 H-PM3/H-AR3/BC-02) (plan-review 2026-11-29-af9f9bb4 H-PM1/H-PM2/H-AR1/H-AR2, BC-01)
**Requirements:** F0010 Phase A approved with operator token `approve-phase-a`, 2026-11-29, including assumptions A1–A5. Phase B approved 2026-11-29 by operator token `approve-phase-b`; the rework (D1 selection rule, D2, D3a ETERNAL, D4a source closure, D5 audit, D8 policy contract) was approved 2026-11-29 in run 2026-11-29-e0dafb48 (operator tokens `approve-phase-a`, `approve-phase-b`); the second rework (D1 inputs, D2 step 4 content binding, D3a `answer_changed`, D8 14 codes) was approved 2026-11-29 in run 2026-11-29-ca0d0b42 (operator token `approve-phase-b`). Plan approval does not formally accept this ADR; the proofs below and explicit operator acceptance are required.
**Amends:** [ADR-0078](ADR-0078-bitemporal-version-contract-and-close-only-immutability.md) D8 (information-state guard), by the rule in D3. ADR-0078's decision text is not edited in place; it carries a pointer to this record.
**Refines:** [ADR-0009](ADR-0009-explicit-change-semantics.md) (vocabulary kept), [ADR-0043](ADR-0043-retention-and-revocation-lifecycle.md) rule 2 (four events; stays Proposed until F0026).

## Context

F0008 stores seven change reasons and applies the D8 guard regardless of reason. That guard protects a known value from silent erasure by a later document, but it also refuses a reviewed retraction of an erroneous extraction (master blueprint §16). Reasons have no written meaning, and the four lifecycle events of ADR-0043 rule 2 have no machine-checkable vocabulary. No caller commits retractions yet.

## Decision Drivers

- A legitimate endorsement and a bad-extraction correction must produce different stored rows from the same values.
- History stays append-only; a retraction is a recorded-time change.
- A retraction must not fabricate a source statement (`EXPLICIT_NEGATIVE`) or make reads return a false `NOT_PROCESSED`.
- Reuse existing authority, commit service, review decisions and F0011 contracts. No new route, role, table or deployable.

## Decision

### D1. Reason table

The seven stored values stay. One pure policy function, `brain_temporal.change_policy.evaluate`, decides every commit. Inputs: reason, whether the caller supplied it, temporal kind, predecessor and successor information state, valid-range equality, end-revision flag, `answer_changed`, slot identity version, review decision facts including `reviewed_answer_matches`. `answer_changed` and `reviewed_answer_matches` are server-derived, never caller-supplied (D2, D3a). Output: allow or a stable refusal code.

| Reason | Meaning | v0.1 commit |
|---|---|---|
| `superseded` | A later legitimate source changed a fact that was true for its period. | Active. Default for a succession or end revision with no reason (shipped behavior). Guard D8 unchanged. |
| `corrected` | The predecessor value was wrong for the range covered; a reviewed replacement exists. | Active. Needs D2 review decision. |
| `retracted` | The predecessor should never have been asserted; no replacement value exists. | Active. D3 rule. |
| `split` | Server-written remainder of a cut version (ADR-0078 D5). | Server-only. A caller value is refused `change_reason_reserved`. |
| `expired` | Reserved for a fact whose own validity lapsed by rule. | Vocabulary only; refused `change_reason_not_available` (owner F0056). |
| `invalidated` | Reserved for a fact ended because an input it was derived from was retracted. | Vocabulary only; refused (owner F0056). |
| `merged` | Reserved for an entity-resolution merge. | Vocabulary only; refused (owner F0027). |

**Selection rule (plan-review H-PM2).** For a reviewed change the review decision action selects the reason, so one reviewed outcome has one reason: `REJECT` selects `retracted` (the value should never have been asserted; no replacement assertion exists) and `CORRECT` selects `corrected` (the decision produced a corrected assertion that the successor answers). `corrected` to `NOT_STATED`/`NOT_FOUND` stays permitted (PRD A1) when the `CORRECT` decision's corrected assertion states that missing answer. A mismatch is refused `change_reason_decision_mismatch`. `superseded` needs no decision.

The table, the closed refusal-code set and the evaluation-case shape are the F0011 contract `change-reason-policy/v1` (D8).

Adding, renaming or removing a value needs a superseding ADR. A contract test requires the domain enum, `canonical-commit-request.schema.json` and the migration CHECK (D6) to agree.

### D2. Review decision for `corrected` and `retracted`

The proposal's existing `review_decision_id` must resolve, inside the commit's unit of work and tenant/KB, to a decision that:

1. has a verified reviewer identity recorded under existing reviewer authority (ADR-0044, ADR-0052);
2. has action `REJECT` for `retracted` or `CORRECT` for `corrected` (never `ACCEPT` or `BLOCKED`; a wrong action is `change_reason_decision_mismatch`); for `corrected`, the corrected assertion created by the decision states the successor's information state (otherwise `review_decision_invalid`);
3. targets the slot being changed through its recorded assertion or version linkage.

4. **Content binding (plan-review H-AR3).** For `corrected` the service resolves the decision's corrected assertion and its immutable `corrected_value` (`ReviewDecisionRow.corrected_assertion_id`/`corrected_value`), normalizes it through the same answer policy that canonicalizes the proposal (`CanonicalCommitService._canonical_value`), and compares the whole normalized answer — typed value, information state and searched scope — to the proposal's under the existing `_same_answer` semantics. The result is `reviewed_answer_matches`. A mismatch (same action, same slot and same state but a different value or a different searched scope) is refused `correction_content_mismatch` and writes nothing. An unresolvable or valueless corrected assertion is `review_decision_invalid`. The caller never supplies the reviewed value; the server derives it. For `retracted` there is no reviewed replacement: the successor's `NOT_STATED`/`NOT_FOUND` state and searched scope are the caller's, validated by the F0007 scope rules, and are not review-bound (F0018 supplies the scope in its orchestration).

Otherwise: `review_decision_required` (absent) or `review_decision_invalid` (present but failing 1–3 or unresolvable in 4). Refusal precedence inside the decision stage: required, invalid, action mismatch (`change_reason_decision_mismatch`), content mismatch (`correction_content_mismatch`). The service never creates the decision; review-to-commit orchestration is F0018. The review decision does not confer commit authority; the caller still needs `fact_slot:commit`.

### D3. Reason-aware information-state guard (amends ADR-0078 D8)

The D8 state guard becomes:

- **`superseded` (explicit or defaulted):** unchanged. A `PRESENT` predecessor closes only to `PRESENT` or `EXPLICIT_NEGATIVE`, else `state_supersession_refused`.
- **`corrected`:** may take `PRESENT` to `PRESENT`, `EXPLICIT_NEGATIVE`, `NOT_STATED` or `NOT_FOUND`. A move to `NOT_STATED`/`NOT_FOUND` additionally needs rule R below.
- **`retracted`:** the predecessor must be `PRESENT` and the successor must be `NOT_STATED` or `NOT_FOUND`, with rule R. `EXPLICIT_NEGATIVE` and `PRESENT` successors are refused `retraction_state_invalid`.

**Rule R (same range).** The successor's valid range equals the predecessor's on both bounds (instant, granularity and zone). The server copies the predecessor's valid bounds, start basis and attestation into the successor; the caller supplies only the information-state value and scope. Because the start is unchanged and nothing positive is asserted, the start-basis guard (`succession_start_unanchored`) and attestation derivation (`start_unattested`, `attestation_mismatch`) do not apply to the retraction successor. A different range is refused `retraction_range_mismatch`. A predecessor that is not `PRESENT` is refused `retraction_predecessor_not_present`. A legacy (non identity-v1) slot is refused `retraction_legacy_slot`.

A retraction touches exactly the named current version. Remainders and successors of other versions are untouched.

The unchanged valid range means the exclusion constraint sees the new row at the same valid range but a later recorded interval, which the close-only trigger already permits after the predecessor's recorded close (ADR-0078 D5). No DDL is needed for the guard.

**Alternatives rejected.** Closing with no successor breaks the D5 insert and makes reads return a false `NOT_PROCESSED`. `EXPLICIT_NEGATIVE` fabricates a source statement. Relaxing the guard for all reasons lets a silent later document erase a known value.

### D3a. Temporal kinds, ETERNAL included (plan-review BC-01)

`change_policy.evaluate` runs in `CanonicalCommitService.commit` after slot lock and current-version load and **before** dispatch to `_commit_v1` or `_commit_eternal`, so no kind bypasses it. Refusal precedence is fixed: kind-shape mismatch (`KIND_SHAPE_MISMATCH`), then reason and decision (`change_reason_*`, `review_decision_*`), then state and range (`retraction_*`, `state_supersession_refused`), then placement guards.

For a current `PRESENT` ETERNAL version (ADR-0081 D7, valid `(,)`, NULL bound columns) a reviewed `corrected` or `retracted` commit that passes the policy replaces it whole in recorded time: the predecessor's recorded interval closes and the successor is inserted with the same `(,)` valid range, kind `ETERNAL`, NULL bounds and the new state, so `ck_cfv_v1_kind_shape` and the exclusion constraint hold. Rule R is trivially satisfied because the range is fixed. A changed answer without a reviewed `corrected`/`retracted` reason keeps `eternal_conflict`. "Changed" is the server-derived `answer_changed` input (D1), computed with the existing `_same_answer` semantics against every overlapping current version; it is distinct from the `end_revision` flag, which is false for ETERNAL (no end changes). An unchanged ETERNAL answer replaces the current version whole exactly as shipped (ADR-0081 D7), with any reason. Fixtures C17 (changed, refused) and C21 (otherwise identical, unchanged, allowed) prove the pair. STATE and EVENT versions follow D3 unchanged; an EVENT retraction copies its single bounded period. Per-member MULTI slots remain independent.

### D4. Reads after a retraction

Reads follow ADR-0078 D9 unchanged. At recorded time before the retraction the original value is returned; at or after it the retracted state is returned for the same valid time. The retraction successor has no positive evidence; its change row carries `retracted`, links predecessor to successor, and the review decision is on the successor version. The withdrawn evidence identities are those of the predecessor and are returned by the history reader (D5), never copied.

### D4a. Source closure for copied attestation (plan-review H-AR2)

A retraction successor (and any later remainder of it) discloses copied attestation dates while holding no positive evidence. Every read that can disclose those dates must authorize the source documents behind them, in the same unit of work, as an addition to the ADR-0078 D4/SEC-F7-02 rule:

- Closure: for a version whose temporal block returns attestation and whose own evidence set is empty, add the evidence and ending evidence of the version reached through `split_of_version_id` and through the `canonical_fact_change` row with reason `retracted` or `corrected` (the from-version), repeating up to depth 8 and cycle-safe. Exceeding the depth or a cycle refuses the whole read non-disclosingly.
- Integration points: the ordinary fact GET dependency discovery in `routes/facts.py`, the validity-unknown read, and the commit response `source_access` for the retraction commit. A repository port `attestation_source_keys(version_id)` supplies the closure so the three call sites share it.
- Failure: any unreadable source gives the existing non-disclosing 404 and discloses no date, even when the slot grant remains. Predecessor evidence is never copied into the successor, so it is never represented as positive support.

### D5. Change-history reader

`brain_provenance.change_history.ChangeHistoryReader.read` is an internal, unrouted reader built on the F0009 source-closure and `prepare_reads` hook. It returns the `change-history-result/v1` contract: ordered change rows with reason (or `unspecified` for legacy null), endpoints, recorded time, review and evidence references, and explicit completeness. Every referenced evidence source and the retracted version's evidence need current READ; any inaccessible reference refuses the whole read with the non-disclosing not found. A recorded-time bound lists only changes recorded at or before it. The read performs zero canonical, domain and learning writes. Its authorization uses the existing AuthX audit, which commits one durable decision record per authorized resource with the read; that audit is mandatory and excluded from the zero-write counters, which cover fact slot, version, change, commit, outbox, assertion, review and learning-reservation tables. An audit-write failure refuses the read without disclosure. Exposure over HTTP is F0020.

### D6. Storage and migration

- Migration `0019_f0010_change_reason_check` adds a CHECK on `canonical_fact_change.reason` for the seven values, validated after a preflight that refuses the upgrade (count plus a limited id list, no repair — the 0013 pattern) if any existing row violates it. Downgrade drops the CHECK; it never alters rows.
- No new table or column: the change row, the successor's `review_decision_id`, and the predecessor's evidence already carry everything. Rebase the revision number at feature G0 if another migration lands.
- `canonical_fact_change` remains append-only; version rows remain close-only.

### D7. Four-event lifecycle vocabulary (ADR-0043 rule 2)

`lifecycle-event/v1` is an F0011 schema discriminated by `event_type`: `SOURCE_WITHDRAWN`, `CANONICAL_RETRACTED`, `ACCESS_REVOKED`, `AUTHORIZED_DELETION`. A pure validator `brain_domain.lifecycle.validate_event` checks type-specific fields and refuses substitution with `lifecycle_event_substitution` (for example a deletion carrying `change_reason=retracted`, or a retraction whose evidence content is deleted). Effects matrix:

| Event | Evidence content | Canonical versions | Derived results | Reads |
|---|---|---|---|---|
| `SOURCE_WITHDRAWN` | Kept; marked withdrawn | None changed; affected version ids identified for review | Identified, not invalidated | Unchanged until a reviewed retraction |
| `CANONICAL_RETRACTED` | Kept | Named version closed in recorded time; retracted-state successor | Affected ids recorded; invalidation is F0056 | Original at earlier recorded time; retracted state after |
| `ACCESS_REVOKED` | Kept | None | None | Current grants deny; history never restores access (ADR-0053) |
| `AUTHORIZED_DELETION` | Removed or tombstoned (ADR-0043 rule 3) | Per F0018 dependency inventory; never a retraction | Per F0018 | Per F0018/F0026 |

F0010 delivers the vocabulary, schema, validator and the CANONICAL_RETRACTED commit only. F0018 records the other three; F0026 proves deletion and restore.

### D8. Policy contract

`change-reason-policy/v1` (`planning-mds/schemas/change-reason-policy-v1.schema.json`) carries the seven-row eligibility table (status, required decision action, predecessor and successor states), the closed set of 14 refusal codes and the `evaluation_case` shape. The feature action runs the shared fixture cases (see the feature's `contract-examples.json`) through the Python policy and the cross-language harness. The evaluation function itself stays internal; refusal codes are RFC 7807 problem codes as for the existing temporal refusals.

## Consequences

- F0018 routes refusals and review decisions into the commit and records the other three events; its source-authority policy composes with D1.
- F0019/F0025 use `superseded`; F0056 will activate `invalidated`/`expired`; F0027 will activate `merged` through a superseding or amending ADR.
- Existing F0008 tests change only where D3 intentionally amends the guard; each amended assertion is listed at G0.
- Guard evaluation stays in the service under the slot lock (ADR-0078 D6); no cross-row trigger.

## Proof Gates Before Acceptance

On PostgreSQL 18 in the F0010 feature action:

1. Reason × temporal kind (STATE, EVENT, ETERNAL) × predecessor-state × successor-state × review-decision-action × answer-changed × reviewed-answer-match matrix (22 shared cases): exact accept/refuse and code for every combination, driven by the `change-reason-policy/v1` fixtures.
2. EX-CHG-001–004 reproduction, including reads at four coordinates around a retraction.
3. Retraction race against a supersession of the same slot (eight or more writers, coordinate grid), atomic rollback injection, replay.
4. Migration 0019 round trip with preflight refusal and snapshot identity; downgrade leaves rows intact.
5. Lifecycle-event conformance, negative substitution fixtures and zero-row definition-only checks.
6. Change-history authorization negatives (revoked source, cross-tenant), zero canonical/domain/learning write counters with the AuthX audit row asserted present, and an audit-failure refusal case.
7. Source closure: after a retraction with the original source revoked and the slot grant retained, GET, validity-unknown and commit response all return the non-disclosing 404; depth-limit and cycle cases refuse; ETERNAL retraction and correction preserve `(,)`.
8. Three-way reason enum agreement and shared cross-language contract results with zero mismatches.

## References

Master blueprint §§16, 76, 106.3, 110.3; ADR-0009, ADR-0043, ADR-0044, ADR-0052, ADR-0053, ADR-0077, ADR-0078, ADR-0079, ADR-0080; F0010 PRD A1–A5.

## Implementation proof refresh — 2026-12-07 (accepted)

Run `2026-12-07-f3dec3e8` repairs independent audit `2026-12-07-bd6422fb`. The implementation preserves full Rule R bound metadata and copied attestation for both reviewed missing correction and retraction. The history output is versioned as `change-history-result/v2` for required durable actor attribution and explicit legacy metadata gaps; immutable v1 remains installed unchanged. Lifecycle schema validation is in `brain_contracts.lifecycle`; pure vocabulary is in domain. No new route, grant, persisted shape or migration is introduced.

Proofs 1–8 are backed by the fresh [test results](../../operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md): policy kind/state/action/content cases; EX-CHG temporal reads; eight-writer race/rollback/replay; migration round trip and refusal; lifecycle substitution conformance; authorized history/audit failure; source closure depth/cycle and ETERNAL; enum agreement and 576 shared cases/1728 results/zero mismatches. Final changed handwritten coverage is 90.62–100%. Independent [code review](../../operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md) and [security review](../../operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md) pass. The reports disclose runtime recovery, host-only restore retries and five unrelated jobs skips.

The operator explicitly accepted this ADR on 2026-12-07 with the reply “yes i approve” to the separate closeout/ADR acceptance question. The Accepted checkbox records that decision; implementation permission and reviewer verdicts alone were not treated as acceptance.
