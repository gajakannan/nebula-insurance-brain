# Gate Decisions — F0013 plan 2026-12-11-55bce0f4 (Phase B rework)

Product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. Action plan, PHASE=B, FEATURE_MODE=existing, contract 2026-12-05, severity profile none. Reworks the Phase B approval of run `2026-12-11-f7db6927` (merged as PR #83). The operator chose this path on 2026-12-12 ("Rework run + evidence fix"). Every `run-gate.py` call passes `--feature F0013`.

## Plan-audit findings (2026-12-12) and dispositions

| # | Severity | Finding | Verification | Disposition |
|---|---|---|---|---|
| 1 | High | The money-basis check targeted slot resolution; committed values are validated later by `FactAnswerPolicy`, which accepts an aggregate-basis value for an each-occurrence slot | Confirmed: `canonical_value` passes only `basis_required` to `parse_answer`; `StoredSlot`/`FactSlotStore.slot()` do not load `fact_slot_qualifier` rows | ADR-0084 D3 split into two boundaries. `QUALIFIER_CODE_UNKNOWN` stays at slot resolution; `BASIS_QUALIFIER_MISMATCH` moves to `FactAnswerPolicy` as an `AnswerReason`, with the store loading qualifiers, the OpenAPI answer-reason widening and regression tests (assembly plan Step 1/5, new Existing Code rows). S0004 AC3 amended (R4) |
| 2 | Medium | KG scope omits `capability:typed-fact-answer` and `capability:offline-contract-bundle` | Confirmed: both nodes exist; absent from F0013 shard | Added to the feature `affects`, S0004 (both) and S0007 (bundle), `adr:0084` and `capability:insurance-gl-ontology-release` related nodes |
| 3 | Medium | Original retrieval result not preserved | Confirmed: artifact trace held an abbreviated fingerprint only | Original output recovered from the session transcript (machine-extracted) into run `2026-12-11-f7db6927` `artifacts/retrieval/`. Fresh dated receipts here: bounded default (partial, output-budget truncation recorded as the discovery exception) and complete (`--max-items 1000`) |
| 4 | Medium | Manifest kept feature-run placeholders (G0 PASS without report, missing diff/usage artifacts) | Confirmed in both this contract's template output and run `2026-12-11-f7db6927` | Original manifest corrected (status/approval unchanged); diff regenerated from `e252b6b`; token usage recorded as an omission; same corrections applied to this run's manifest. Framework follow-up: `init-run.py --action plan` seeds feature-run placeholders (also present in F0010 rework run `2026-11-29-ca0d0b42`) |

## Gate Decisions

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G4 | PASS | Architect | 2026-12-12T01:00:00+00:00 | Shards updated (F0013 affects + S0004/S0007 mappings, adr:0084 and capability:insurance-gl-ontology-release related nodes); kg compile and check-drift passed on the first attempt. Post-edit routing lookup returns `capability:typed-fact-answer`, `capability:offline-contract-bundle` and `answers.py` | No | G5 exit validation |

## G5 pre-approval exit validation — PASS

The gate journal records validate-stories, generate-story-index, validate-trackers (skip-feature-evidence), kg-write-coverage, kg-check-drift-exit, kg-check-reproducible and validate-templates in order, each exit 0 (`commands.log`).

## Pending checkpoint (superseded by the approval below)

G5 required the operator's explicit approval of the reworked Phase B: ADR-0084 D3's two enforcement boundaries (`QUALIFIER_CODE_UNKNOWN` at slot resolution; `BASIS_QUALIFIER_MISMATCH` in `FactAnswerPolicy` with qualifier-loading store, OpenAPI answer-reason widening and regression tests), the assembly-plan changes, S0004 AC3 amendment R4, and the added KG capability scope. Suggested token: `approve-phase-b`.

## G5 explicit Phase B architecture re-approval

- Stage: G5
- Checkpoint: approve-phase-b
- Approval token: `approve-phase-b`
- Actor: user (operator)
- Recorded at: 2026-12-12T00:55:36+00:00
- Decision: APPROVED for the reworked Phase B of F0013, run 2026-12-11-55bce0f4.
- Scope: ADR-0084 D3 two-boundary enforcement (`QUALIFIER_CODE_UNKNOWN` at slot resolution; `BASIS_QUALIFIER_MISMATCH` in `FactAnswerPolicy` with qualifier-loading store, OpenAPI answer-reason widening and regression tests); assembly-plan changes; S0004 AC3 amendment R4 (46 ACs); added KG capability scope; evidence corrections to run 2026-12-11-f7db6927. Approval-status edits (STATUS, README, PRD, assembly plan, GETTING-STARTED, ADR-0084, BLUEPRINT §4.21, F0013 shard) were made before attestation.

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G5 | PASS | Operator / Architect | 2026-12-12T00:55:36+00:00 | Exact token approve-phase-b recorded and attested; post-approval KG refresh and approve-plan publication (superseding run 2026-12-11-f7db6927's planning approval) run through run-gate.py | No | Independent plan-review before the feature action |
