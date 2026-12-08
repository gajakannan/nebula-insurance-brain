# Feature Assembly Plan — F0010: Change/retraction semantics

**Status:** Phase B approved 2026-11-29 (`approve-phase-b`, run `2026-11-29-010bdb00`); rework run `2026-11-29-e0dafb48` (plan-review `2026-11-29-af9f9bb4`) approved 2026-11-29 (`approve-phase-b`); second rework run `2026-11-29-ca0d0b42` (plan-review `2026-11-29-ef72e359`) approved 2026-11-29 (`approve-phase-b`); implemented 2026-11-30 and reconciled in operator-approved remediation `2026-12-07-f3dec3e8` on 2026-12-07.
**Governing decision:** [ADR-0083](../../../architecture/decisions/ADR-0083-reason-aware-change-semantics-and-lifecycle-events.md) (Accepted 2026-12-07; amends ADR-0078 D8; refines ADR-0009 and ADR-0043 rule 2).

## Overview

F0010 adds a pure change-reason policy at the existing temporal commit boundary, a reviewed retraction path, a four-event lifecycle vocabulary and an internal change-history reader. No route, role, grant, table, deployable, UI or model call is added. One CHECK migration (0019) guards the stored vocabulary. Retraction is the only new canonical write; everything else is validation, contract or read behavior.

## G0 Reconciliation

G0 verification is recorded in the current run's g0-assembly-plan-validation.md. The original plan verification points were: the current migration head (0018 at plan time), `brain_temporal/commit.py` guard location, and the F0009 `prepare_reads` hook. Planning reconciliations are in the run's gate-decisions.

## Build Order

1. **Policy and vocabulary (S0001, S0002 AC3–AC6)** — pure `change_policy.evaluate`, refusal codes, reason table, enum agreement.
2. **Commit integration (S0002, S0003)** — wire the policy into `_commit_v1` under the slot lock; retraction successor placement; review-decision resolution.
3. **Lifecycle vocabulary (S0004)** — `lifecycle-event/v1` schema, domain enum, validator, substitution refusals.
4. **Change-history reader (S0005)** — `ChangeHistoryReader` over the F0009 closure; `change-history-result/v1`.
5. **Migration and delivery proof (S0006)** — migration 0019 CHECK with preflight; contract delivery; regression, coverage.

## Existing Code (Must Be Modified)

| Path | Change |
|---|---|
| `engine/packages/brain-temporal/src/brain_temporal/commit.py` | `commit` runs `change_policy.evaluate` before kind dispatch (ADR-0083 D3a); `_commit_v1` retraction successor placement copies the predecessor range, basis and attestation; `_commit_eternal` replaces a changed ETERNAL answer whole for reviewed `corrected`/`retracted`, keeping `eternal_conflict` otherwise; default reason rule |
| `engine/apps/api/src/brain_api/routes/facts.py` (dependency discovery near line 125), the validity-unknown read and the commit-response `source_access` | Add `attestation_source_keys` closure (ADR-0083 D4a) so copied attestation never discloses an unreadable source |
| `engine/packages/brain-persistence/src/brain_persistence/` (repository) | Port `attestation_source_keys(version_id)`: depth-8, cycle-safe walk over `split_of_version_id` and `retracted`/`corrected` change links |
| `engine/packages/brain-domain/src/brain_domain/facts.py` | Reason metadata (active/reserved/server-only); no new enum values |
| `engine/packages/brain-temporal/src/brain_temporal/errors.py` (or the module defining `TemporalReason`) | New refusal reasons below |
| `engine/packages/brain-contracts/.../canonical-commit-request.schema.json` | Description only; enum unchanged |
| `engine/packages/brain-provenance/src/brain_provenance/` | Add the change-history reader beside the F0009 reader; reuse closure and `prepare_reads` |
| `engine/migrations/versions/` | New `0019_f0010_change_reason_check.py` |

## New Files

| Path | Purpose |
|---|---|
| `engine/packages/brain-temporal/src/brain_temporal/change_policy.py` | Pure `evaluate(...) -> Allow | Refuse(code)` |
| `engine/packages/brain-domain/src/brain_domain/lifecycle.py` | `LifecycleEventType`, `validate_event` |
| `engine/packages/brain-provenance/src/brain_provenance/change_history.py` | `ChangeHistoryReader` |
| `planning-mds/schemas/lifecycle-event-v1.schema.json`, `change-history-result-v1.schema.json` | Design schemas (adopted into F0011 `sources.yaml` at feature time) |
| Tests under the packages above and `engine/tests/integration/test_f0010_*.py` | Unit and PostgreSQL proof |

The tables above preserve the original Phase B design. As-built paths are recorded in contract-inventory.yaml, kg-source/bindings/f0010.yaml and the remediation reconciliation below.

## Step 1 — Policy and vocabulary (S0001, S0002 AC3–AC6)

`evaluate` inputs: reason (explicit or defaulted), supplied-by-caller flag, temporal kind, `answer_changed`, `reviewed_answer_matches`, predecessor and successor information state, `same_range`, `is_end_revision`, identity-v1 flag, resolved review-decision facts. Refusal codes (HTTP 422 problem `code`, audited as `operation_outcome = failed`, no rows written):

| Code | Condition |
|---|---|
| `change_reason_reserved` | Caller supplied `split` |
| `change_reason_not_available` | Caller supplied `expired`/`invalidated`/`merged`; body names owner F0056/F0027 |
| `change_reason_required` | `PRESENT` to `NOT_STATED`/`NOT_FOUND` with no explicit reason |
| `change_reason_decision_mismatch` | `retracted` without a `REJECT` decision, or `corrected` without a `CORRECT` decision |
| `correction_content_mismatch` | `corrected` whose normalized proposal (value, state, searched scope) differs from the decision's corrected assertion value |
| `review_decision_required` / `review_decision_invalid` | `corrected`/`retracted` without a valid ADR-0083 D2 decision |
| `retraction_state_invalid` | `retracted` with a successor other than `NOT_STATED`/`NOT_FOUND` |
| `retraction_range_mismatch` | Successor range differs from the predecessor's |
| `retraction_predecessor_not_present` | Predecessor state is not `PRESENT` |
| `retraction_legacy_slot` | Slot is not identity-v1 |
| `state_supersession_refused` | Existing code, `superseded` PRESENT to NOT_* |
| `eternal_conflict` | Existing code; ETERNAL changed answer without a reviewed `corrected`/`retracted` |

The table, the closed 14-code set and the evaluation-case shape (including server-derived `answer_changed` and `reviewed_answer_matches`) are the F0011 contract `change-reason-policy/v1`; the 22 fixture cases in `contract-examples.json` run through the Python policy and the cross-language harness. Precedence (ADR-0083 D3a): kind shape, then reason/decision, then state/range, then placement guards.

Reconciliation: S0001 AC4's "end a version without a successor" is realized as the `PRESENT`-to-missing transition, because no commit path ends a version without a replacement row (ADR-0078 D5). End revisions follow S0002 AC6: reason optional, default `superseded` as shipped, explicit `retracted` refused.

## Step 2 — Commit integration (S0002, S0003)

Inside the existing unit of work and slot lock, and before dispatch to `_commit_v1`/`_commit_eternal`, run the policy for every temporal kind. For an ETERNAL predecessor a passing reviewed `corrected`/`retracted` closes the predecessor in recorded time and inserts the successor with valid `(,)`, NULL bounds and the new state (D3a). Before the policy, resolve the decision (ADR-0083 D2 steps 1–4): load the corrected assertion's `corrected_value`, normalize it with `_canonical_value`, and derive `answer_changed` (against current versions) and `reviewed_answer_matches` with `_same_answer`; the repository decision port returns the corrected value, not just an id. Then, for STATE/EVENT: resolve and validate the review decision (tenant/KB, reviewer authority, action `CORRECT`/`REJECT`, slot linkage); run `evaluate`; for a retraction build the successor from the predecessor (valid bounds, start basis, attestation) plus the caller's state/scope value; close the predecessor's recorded interval; insert the successor with `review_decision_id` and empty positive evidence; insert one change row with reason `retracted`; write commit, audit and outbox exactly once. Idempotency and `stale_version`/`temporal_conflict` behavior are unchanged. No HTTP envelope changes.

## Step 3 — Lifecycle vocabulary (S0004)

Add the `lifecycle-event/v1` schema (per-type `effects` constants), the domain enum and validator. Substitution (deletion carrying `retracted`; retraction with deleted evidence content) is refused `lifecycle_event_substitution`. No persistence or workflow; F0018 records the other three events.

## Step 4 — Change-history reader (S0005)

`ChangeHistoryReader.read(root, recorded_as_of=None)` returns `change-history-result/v1`: deterministic order (`recorded_at`, then change id), legacy null reason as `unspecified` with `LEGACY_REASON_UNSPECIFIED`, bounded traversal with explicit incompleteness. All referenced evidence and the retracted version's evidence need current READ through `prepare_reads`; any denial gives the non-disclosing not found. Exported factory only; no route. The reader uses the existing AuthX audit (one durable decision per authorized resource, committed with the read); the zero-write counters cover fact slot, version, change, commit, outbox, assertion, review and learning-reservation tables and exclude the audit rows; an audit-write failure refuses the read.

### Ordinary-read source closure (S0003 AC10)

Wire the `attestation_source_keys` closure into the three disclosing paths listed in Existing Code, in the same unit of work as the read or commit; any unreadable source returns the existing non-disclosing 404.

## Step 5 — Migration and delivery proof (S0006)

Migration `0019_f0010_change_reason_check`: preflight counts rows with a reason outside the seven values and refuses (count + limited ids, no repair); then `ADD CONSTRAINT ck_canonical_fact_change_reason CHECK (reason IN (...))`. Downgrade drops the CHECK and never touches rows. Adopt all three schemas (`lifecycle-event-v1`, `change-history-result-v1`, `change-reason-policy-v1`) through the F0011 pipeline with consumer inventory ([contract-inventory.yaml](contract-inventory.yaml)); run the shared cross-language cases and the three-way enum test.

## Acceptance Criteria to Implementation / Proof Map

| AC | Step | Proof |
|---|---|---|
| F0010-S0001 AC1 | Step 1 | Glossary/example definitions plus mutual-exclusion table test |
| F0010-S0001 AC2 | Step 1 | Policy refuses `split` input; zero-row assertion |
| F0010-S0001 AC3 | Step 1 | Policy table: active vs `change_reason_not_available` |
| F0010-S0001 AC4 | Step 1 | Succession default vs explicit-reason-required cases |
| F0010-S0001 AC5 | Step 1 | Three-way enum agreement test + superseding-ADR rule doc |
| F0010-S0001 AC6 | Step 2 | Refusal audit through F0002 durable decision; zero success rows |
| F0010-S0001 AC7 | Step 1 | Decision-action fixtures C03–C06 and content-binding fixtures C19, C20, C22 (`change-reason-policy/v1`); EX-CHG-005 |
| F0010-S0002 AC1 | Step 2 | EX-CHG-001 reads at recorded/valid coordinates |
| F0010-S0002 AC2 | Step 2 | EX-CHG-002 change-row query vs EX-CHG-001 |
| F0010-S0002 AC3 | Step 1 | Start-anchoring guard retained (`succession_start_unanchored` negative) |
| F0010-S0002 AC4 | Step 2 | Review-decision resolution refusals (D2) |
| F0010-S0002 AC5 | Step 2 | Same values committed twice: row/audit/explanation diff |
| F0010-S0002 AC6 | Step 2 | End-revision fixtures never infer corrected/retracted |
| F0010-S0002 AC7 | Step 2 | Retroactive supersession keeps server `split` remainders |
| F0010-S0003 AC1 | Step 2 | EX-CHG-003 retraction over exact range, recorded-time only |
| F0010-S0003 AC2 | Step 2 | Four-coordinate bitemporal reads |
| F0010-S0003 AC3 | Step 2 | Refusal matrix: reason, review, authority, range, state |
| F0010-S0003 AC4 | Step 2 | `superseded` PRESENT→NOT_* still refused |
| F0010-S0003 AC5 | Step 2 | No `EXPLICIT_NEGATIVE`; no new positive evidence |
| F0010-S0003 AC6 | Step 2 | Full reason × state × successor matrix + ADR-0078 D8 amendment pointer |
| F0010-S0003 AC7 | Step 2 | Named-version-only retraction; affected ids recorded |
| F0010-S0003 AC8 | Step 2 | Atomic single commit/change/audit/outbox; replay; rollback injection; race |
| F0010-S0003 AC9 | Step 2 | ETERNAL fixtures C15–C17, C21, C22 on PostgreSQL: `(,)` preserved, recorded-time only, precedence per kind |
| F0010-S0003 AC10 | Step 2 | Revoked-source GET/validity-unknown/commit-response negatives with slot grant retained; depth/cycle refusals |
| F0010-S0004 AC1 | Step 3 | Effects matrix review + schema fixtures |
| F0010-S0004 AC2 | Step 3 | Retraction is the only version-changing event; zero-row checks for other three |
| F0010-S0004 AC3 | Step 3 | Withdrawal creates zero version/change rows |
| F0010-S0004 AC4 | Step 3 | Revocation leaves data unchanged; reads deny |
| F0010-S0004 AC5 | Step 3 | Deletion/retraction substitution negatives |
| F0010-S0004 AC6 | Step 3 | Schema conformance incl. cross-language |
| F0010-S0005 AC1 | Step 4 | Expected-history fixtures incl. retraction row |
| F0010-S0005 AC2 | Step 4 | Retracted version identity without content unless readable |
| F0010-S0005 AC3 | Step 4 | Legacy null reason → `unspecified` + incomplete note |
| F0010-S0005 AC4 | Step 4 | Whole-read non-disclosing refusal for any inaccessible reference |
| F0010-S0005 AC5 | Step 4 | Recorded-as-of bound before/after retraction |
| F0010-S0005 AC6 | Step 4 | Zero canonical/domain/learning writes with AuthX audit asserted present; audit-failure refusal; no route |
| F0010-S0006 AC1 | Step 5 | Migration 0019 round trip; downgrade leaves retraction rows intact; preflight refusal |
| F0010-S0006 AC2 | Step 5 | F0011 schemas, fixtures, consumer inventory, CI enum test |
| F0010-S0006 AC3 | Step 5 | Existing F0007/F0008/F0009 regression; amended assertions listed |
| F0010-S0006 AC4 | Step 5 | ADR-0083 pointer, glossary, examples validated |
| F0010-S0006 AC5 | Step 5 | ≥80% changed-code coverage; PostgreSQL rollback/race/migration |
| F0010-S0006 AC6 | Step 5 | Negative scope assertions: no role/grant/route/UI/model/learning |

## Scope Breakdown and Handoffs

| Item | Owner |
|---|---|
| Review-to-commit orchestration, source authority, recording of withdrawal/revocation/deletion, RLS | F0018 |
| Automatic endorsement supersession | F0019, F0025 |
| HTTP history/retraction routes | F0020 |
| Reviewer UI and display | F0022, F0023 |
| Deletion and restore proof | F0026 |
| `expired`/`invalidated` activation and derived invalidation | F0056 |
| `merged` activation | F0027 |

## Integration Checkpoints and Completion Criteria

1. Step 1 unit matrix and the 22 policy fixtures green, including refusal codes. 2. Step 2 PostgreSQL EX-CHG-001–003. 3. Step 3 conformance. 4. Step 4 authorization negatives. 5. Step 5 migration round trip, regression, ≥80% changed-code coverage, ADR-0083 proofs 1–7.

## Risks and Blockers

- **Guard amendment regression:** existing F0008 tests assert refusal of `PRESENT` to missing for any reason. List each amended assertion at G0; `superseded` assertions must not change.
- **Review-decision linkage:** the D2 slot linkage depends on how F0009 stores decisions against assertions and versions; verify at G0 before coding.
- **Scope of retraction successor value:** the caller supplies the F0007 scope searched; F0018 must supply it. Missing scope is refused by the existing F0007 validator.
- **ADR-0083 Accepted 2026-12-07** after explicit operator approval and fresh remediation proof; ADR-0043 stays Proposed until F0026.
- **Migration number** may need rebasing at G0.
- **Decision port:** the F0009 review-decision repository must expose `corrected_value`; verify the port at G0 (`ReviewDecisionRow.corrected_value` exists).
- **Source closure depth:** depth 8 and the three integration points are design choices (ADR-0083 D4a); verify the `evidence_artifact_keys` signature at G0.
- **ETERNAL MULTI members:** confirm per-member independence at G0 with `_commit_eternal`.

## DI Registration / Runtime Deployment

None. The reader is an exported factory like the F0009 reader. No deployable, environment variable or secret is added.

## Planning Status and Follow-ups

Phase B design drafted 2026-11-29. Original follow-ups were plan-review before implementation and operator ADR acceptance. ADR-0083 was accepted 2026-12-07; F0018’s README retains the future process obligations.

## Remediation design reconciliation — 2026-12-07

Audit `2026-12-07-bd6422fb` is addressed by run `2026-12-07-f3dec3e8`. Preserve the approved feature scope and the original evidence; this amendment documents the concrete repair.

- Rule R applies to both reviewed retractions and corrected missing answers. Match complete bound instants, granularity, zone and end state; copy predecessor bounds, basis, attestation and unknown-validity metadata on every missing successor. Positive corrections retain ordinary placement. Corrected missing answers retain reviewed-source authorization.
- S0005 AC1 actor kind comes only from the version commit’s linked successful COMMIT authorization audit, using a bounded batch query. Never derive it from the current history reader. Missing/ambiguous legacy attribution is explicit with incomplete metadata. Publish `change-history-result/v2` with required actor attribution and incompleteness constraints; keep the released v1 schema and identity byte-identical. No HTTP route changes.
- Move lifecycle schema validation to `brain_contracts.lifecycle.validate_event`; domain retains pure event enum and rejection types. All original schema/substitution fixtures remain. Bound review-decision linkage through SQL EXISTS rather than materializing every version in a slot.
- CI selects all four F0010 PostgreSQL modules, including ETERNAL, under the migration-admin environment. Final regression, coverage, conformance and security artifacts capture exact commands and environment in the remediation run.
- F0018’s README carries pre-action plan-review and pre-edit KG obligations; no F0018 functionality is implemented. Formal ADR-0083 acceptance was explicitly approved by the operator on 2026-12-07 after fresh proof/review.
