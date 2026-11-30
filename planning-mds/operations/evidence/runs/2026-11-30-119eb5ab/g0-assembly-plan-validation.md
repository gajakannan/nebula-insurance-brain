# F0010 G0 — Assembly plan validation

Reviewer: Claude (Sonnet 5.5) / Architect
Date: 2026-11-30
Verdict: PASS
Run: 2026-11-30-119eb5ab
Product: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain

Result: PASS

The approved Phase B plan (runs 2026-11-29-010bdb00, -e0dafb48, -ca0d0b42; branch base 42fe8ae) is the implementation baseline. I reconciled it; no new plan was authored.

**Process deviation:** no fresh plan-review preceded this feature action although the plan's Planning Status asks for one, and ADR-0083 is still Proposed. The operator ordered the run explicitly on 2026-11-30. G3 reviewers read the reconciliations below as plan-level design.

## Verified plan claims against code

| Plan claim | Code evidence | Result |
|---|---|---|
| Migration head is 0018 | `engine/migrations/versions/0018_f0021_browser_sessions.py` | Confirmed; 0019 follows with no rebase |
| Guard lives in `commit.py` | `CanonicalCommitService._guard` (the plan says `TemporalCommitService`; the class is `CanonicalCommitService`) | Name reconciled |
| F0009 `prepare_reads` hook exists | `brain_security/execution.py:367` | Confirmed; reused by the history reader |
| `ReviewDecisionRow.corrected_value` exists | `brain_persistence/models.py` | Confirmed |
| Decisions link to slots | No slot column exists | **Reconciled:** linkage is derived: the decision's review-item assertion must be cited by a slot version's evidence or by a version's own decision (`resolve_review_decision`) |
| Reviewer authority (D2 step 1) | Authority is decided by the review route | **Reconciled:** a durable `review_decision_recorded` audit event for the decision and reviewer is required |
| `evidence_artifact_keys(refs, *, scope)` signature | `repositories.py` | Confirmed; closure reuses it |
| ETERNAL MULTI members independent | Members are separate slots (`slot_role=MEMBER`) | Confirmed |
| Retraction needs no source READ | No positive evidence is written | Source check skipped when the retraction cites none; D4a closure covers copied attestation |
| `lifecycle.py` in brain-domain | `brain-contracts` depends on `brain-domain` | **Deviation:** contract runtime imported lazily inside `validate_event` to avoid a package cycle |

## Amended F0008/F0011 assertions (listed per the plan)

1. `test_s0005_ac5_present_is_not_replaced_by_a_non_value_state`: explicit `superseded` keeps `state_supersession_refused`; a bare commit to NOT_FOUND/NOT_STATED is now `change_reason_required`.
2. `test_s0003_ac2_correction_splits_again…`: the fixture used `corrected` without a review decision; it is a succession, so it now uses `superseded`.
3. `test_d8_state_guard`: passes `superseded` explicitly.
4. `test_installed_bundle_resource_count_and_identity`: 32 to 35 resources.

## Scope, dependencies, ownership

Backend owns policy, commit, repository, reader, migration. QE owns the matrix and PostgreSQL proofs. DevOps owns migration 0019 and the contract pipeline. Security owns source closure and reader authorization. Frontend and AI are out of scope. F0008, F0009 and F0011 are shipped. The five-role matrix in STATUS.md is reconfirmed.
