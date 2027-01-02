# Gate Decisions — F0015 plan 2027-01-01-7e900ab2 (A+B rework)

Reworks plan run `2027-01-01-ddbed5f3` after plan review `2027-01-01-54fae024` returned CONDITIONALLY READY. The operator asked for a rework that fixes all nine findings. FEATURE_MODE=existing.

## Findings and dispositions

| ID | Disposition | Phase |
|---|---|---|
| H1 duplicate rows and shared editions | R8: rows are matched as rows, in order, and never merged for an unknown location (S0005 AC5) | A, then design in B |
| H2 delivery contract | R10: outcome contents, completion and retry (S0005, S0006 interaction contracts); signatures in Phase B | A, B |
| M1 schema revision and role matrix | Assembly plan Step 3 and file tables | B |
| M2 loader cycle | Move the strict loader; assembly plan Step 1 | B |
| M3 value matching | R9 (S0006 AC5), assumption A16 | A, B |
| M4 queue before the pypdf upgrade | R11 (S0007 AC9) | A, B |
| M5 integration list | Assembly plan file tables | B |
| L1 products aggregate label | R9: nearest label, parentheses ignored | A, B |
| L2 extra read grant | Migration 0023 grants | B |

**Correction to M4.** The review suggested draining or resubmitting queued documents. Resubmitting does not work: `submission.py` `_identity` reuses the recipe of any earlier job for the same source, whatever its state. Only draining before the upgrade works, and sources whose jobs already ended without content stay blocked. R11 says so. Changing that existing behavior is outside F0015; it is listed as a follow-up.

**G1.** No operator question is open. R8–R11 and A16–A17 refine approved criteria; D1–D4, A1–A15 and R1–R7 stand. Still 53 criteria. `artifacts/test-results/rules.txt` applies the new rules to 13 synthetic cases, all as intended; it is a planning model, not product proof.

## Gate Decisions

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G1 | PASS | Product Manager | 2027-01-01T22:35:59-05:00 | Nine findings dispositioned; amended criteria have named outcomes | No | Operator reviews at G3 |
| G2 | PASS | Product Manager | 2027-01-01T22:35:59-05:00 | validate-stories rc 0 and validate-trackers --skip-feature-evidence 0 errors, 0 warnings, both run by hand because G2 declares no operations; story titles and index unchanged; dependencies unchanged since run 2027-01-01-ddbed5f3 | No | G3 re-approval |
| G3 | PASS | Operator / Product Manager | 2027-01-01T22:38:33-05:00 | Operator token `approve-phase-a` recorded below | No | Phase B |
| G4 | PASS | Architect | 2027-01-01T22:39:23-05:00 | F0015 shard note updated; compile and drift check run by the gate; no new node or binding is needed | No | G5 |
| G5 | PASS | Operator / Architect | 2027-01-01T22:46:47-05:00 | Seven exit validations passed; operator token `approve-phase-b` recorded below | No | Fresh plan-review before the feature action |

Decisions: `PASS`, `PASS WITH RECOMMENDATIONS`, `FAIL`, `SKIP`. Blocking values: `Yes` / `No`.

## Pending checkpoint (superseded by the approval below)

G3 requires the operator's explicit re-approval of Phase A: R8–R11, A16 and A17. Suggested token: `approve-phase-a`.

## G3 explicit Phase A re-approval

- Stage: G3
- Checkpoint: approve-phase-a
- Approval token: `approve-phase-a` (operator's exact reply)
- Actor: user (operator)
- Recorded at: 2027-01-01T22:38:33-05:00
- Scope: amendments R8-R11 and assumptions A16-A17
- Decision: APPROVED

## Phase B dispositions

| ID | Fixed in |
|---|---|
| H1, M3, L1 | Assembly plan Step 5, design `runtime_rules`, ADR-0087 D5 |
| H2 | Assembly plan Step 6: port types, `extraction-outcome/v1`, `CompiledDelivery`, completion and retry; ADR-0087 D6 |
| M1, L2 | Assembly plan Step 3 and Existing Code table. 0023 declares its own matrix; the archived F0018 document and migration 0022 stay unchanged |
| M2 | Step 1: `brain_ontology` reads YAML and passes parsed data, so the new package needs no loader |
| M4 | Build Order, Step 0 |
| M5 | Existing Code table |

## Pending checkpoint (superseded by the approval below)

G5 requires the operator's explicit approval of the reworked architecture. Suggested token: `approve-phase-b`.

## G5 explicit Phase B re-approval

- Stage: G5
- Checkpoint: approve-phase-b
- Approval token: `approve-phase-b` (operator's exact reply)
- Actor: user (operator)
- Recorded at: 2027-01-01T22:46:47-05:00
- Scope: reworked assembly plan, extraction-profile design and ADR-0087 (stays Proposed)
- Decision: APPROVED. Approval-status edits were made before attestation.
