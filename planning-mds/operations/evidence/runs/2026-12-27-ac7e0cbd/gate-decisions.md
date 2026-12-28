# Gate Decisions — F0018 plan run 2026-12-27-ac7e0cbd

**NEBULA_PRODUCT_ROOT:** `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
**Action / phase / scope:** plan / A+B / base-run-only

## Gate Decisions

| Gate | Decision | Decider | Date | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G1 | PASS | Product Manager | 2026-12-27 | Operator confirmed Q1/Q2; PRD/stories and examples updated; all 70 ACs are testable; strict stories/reference checks pass; run-gate.py completed G1 | No | G3 explicit Phase A approval remains separate |
| G2 | PASS | Product Manager | 2026-12-27 | Story index regenerated; tracker-only validator has zero errors/warnings; six approved dependency references recorded; run-gate.py completed G2 | No | Keep generated tracker regions compiler-owned until Architect Phase B |
| G3 | PASS | Operator / Product Manager | 2026-12-27 | Operator explicitly approved the complete requirements package with exact token approve-phase-a | No | Attest checkpoint and complete G3; A+B manifest remains draft until G5 |
| G4 | PASS | Architect | 2026-12-27 | Architect-authored feature/story and canonical/schema/event bindings compiled; kg-check-drift passed on first attempt | No | G5 ordered validation and explicit architecture review |
| G5 | PASS | Operator / Architect | 2026-12-27 | All seven exit checks passed before explicit operator token approve-phase-b; both Q1/Q2 decisions reaffirmed | No | Checkpoint attestation and final scripted refresh/publication recorded in gate-state.json; manifest publisher is authoritative |

## Clarification decisions (operator response recorded)

- Q1 — CONFIRMED: explicit authorized operator attestation binds exact source/document version to source family/business context, separately from document classification. Preserve ownership and attesting actor/time; validate current authority and the exact attestation at commit. Transport/storage are Architect-owned after G3.
- Q2 — CONFIRMED: canonical acceptance of a referral requires a matching corrected/new operator-approved source-authority policy and fresh evaluation of the exact proposal under current authorization. Ordinary review cannot override missing/conflicting source authority; no separate authority override is added.
- Operator exact response: **“yes to both”** (2026-12-27), answering the two clarification questions presented at G1. This confirms Q1/Q2 only and is not the G3 Phase A approval token.

## Reconciliation

- Current ROADMAP/shard/BLUEPRINT place F0018 in Now; the reserved README's Later header was stale and is corrected in the authored README.
- Existing assembly plan: absent. No prior architecture overwritten; canonical/ontology shards remain untouched in Phase A.
- F0065 H1–H3/contract rework is a coordination obligation, not authority to execute another feature's plan. F0018 records the derivation/access hook; the independent F0065 rework remains pending.

## Approval tokens

- **Phase A / G3:** exact operator response **`approve-phase-a`** approving ten stories / 70 ACs and the recorded Q1/Q2 decisions. Recorded at 2026-12-28T04:01:04.357439+00:00; actor: operator; attesting role: product-manager.
- **Phase B / G5:** exact operator response **`approve-phase-b`**, received after all seven pre-approval exit operations passed. Recorded at 2026-12-28T04:29:06.026717+00:00; actor: operator; attesting role: architect. The same message explicitly reaffirmed both Phase A yes answers. All approval-status edits are made before the checkpoint attestation and final G5 rerun.
- Q1/Q2 clarification “yes to both” is a requirement decision, distinct from the Phase A approval token above. The A+B manifest stays draft until scripted G5 publication.

## Phase B reconciliation (Architect)

R1–R7 in feature-assembly-plan.md reconcile the unused durable idempotency contract, marker-only projector, reviewed-retraction empty evidence shape, safe legacy write cutover, F0065 producer boundary, absence of an existing F0018 assembly plan and absent optional API guide files. The accepted Phase A ACs are unchanged. New schema fields are technical carriers for the approved basis; no ordinary-review override or new end-user grant. G3 evidence remains historical and valid; G4/G5 are not yet passed.

## Reaffirmed Phase A decisions at Phase B approval

The operator restated that both questions received a yes in Phase A:

1. Use explicit authorized operator attestation to identify an authenticated issued package.
2. Require a matching approved source-authority policy before accepting a referred proposal, without an ordinary-reviewer override.

These are preserved as controlling requirements in PRD Q1/Q2, S0001 AC4/AC6, S0003 AC6, the approved assembly/commit design and the authored F0018 shard. No override or automatic source classification is introduced. Plan approval does not itself deploy/approve a runtime policy release or formally accept ADR-0086.
