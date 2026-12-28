# Gate Decisions — F0018 plan run 2026-12-28-1668e166

**NEBULA_PRODUCT_ROOT:** `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
**Action / phase / scope:** plan / B / base-run-only

## Gate Decisions

| Gate | Decision | Decider | Date | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G1–G3 | NOT APPLICABLE | - | 2026-12-28 | PHASE=B. Phase A approval of run 2026-12-27-ac7e0cbd (`approve-phase-a`) still covers the unchanged requirements | No | - |
| G4 | PASS | Architect | 2026-12-28 | KG source updated and compiled; drift check passed | No | - |
| G5 | PASS | Operator / Architect | 2026-12-28 | All seven exit checks passed before the explicit operator token approve-phase-b | No | Attestation, final refresh and publication are recorded in gate-state.json; the manifest is authoritative |

## Finding repairs

| Finding | Severity | Repair | Where |
|---|---|---|---|
| CR-001 | High, missing owner | AI Engineer owns step 5b; neuron files and all connection owners listed; verified worker identity; `next_dispatch_scope`; host-wide `active_job_count` | database-boundaries Worker identity, Connection inventory; assembly plan 5a–5c; STATUS |
| ARCH-001 | High | Separate `activate-policy`/`deactivate-policy` with replacement and rollback | commit-design Policy activation; operator schema |
| ARCH-002 | High | Seven commands mapped to capability, record and event; `operator_command` key store; `provision_capability.py`; four event types added | commit-design Operator commands, Capability provisioning |
| ARCH-003 | High | Every refusal code classified; `COMMIT_REFERRAL` item, anchor, assertions, identity and closure | commit-design Refusal taxonomy to Referral closure |
| ARCH-004 | Medium | Nullable expectations; `read_basis`; 409 body with the current basis | commit-design Obtaining the commit basis; basis and problem schemas |
| ARCH-005 | Medium | Referral fingerprint excludes the idempotency key | commit-design Referral identity |
| ARCH-006 | Medium | Withdrawal never affects reads; it stops new acceptance; closed `target_kind` | commit-design lifecycle table; lifecycle and operator schemas |
| ARCH-007 | Medium, partly open | Threat-model inputs recorded; independent Security review is a hard stop before 0022 code | authorization-review F0018 section |
| ARCH-008 | Medium | One 503; 409/422 codes listed; older duplicate BadRequest removed | brain-api.yaml |
| PM-001 | Low | Stale text refreshed; signoff table rejoined | STATUS, README, worked-examples, BLUEPRINT |

Two problems beyond the review were found while repairing it: row security would have silently narrowed the host-wide queue limit, and a REJECT on a referral could have been reused as a retraction basis. Both are handled in the design.

## Decisions approved by the operator

1. **Withdrawn source:** existing facts stay readable; new proposals citing it go to review.
2. **Temporal refusals that create a review task:** `start_unattested`, `attestation_mismatch`, `succession_start_unanchored`, `state_supersession_refused`, `eternal_conflict`. All others do not.
3. **A rejected referral** closes; the same proposal opens no further task.
4. **Releasing a policy does not activate it;** activation is a second operator command.
5. **Fair rotation across knowledge bases** replaces global oldest-first job order.
6. **Provisioning separation of duties is recorded, not enforced,** in v0.1 (Security question 1).

## Reconciliation

R8–R17 in feature-assembly-plan.md record each change to the previously approved design. The earlier approval is superseded only when approve-plan.py publishes this run.

## Approval tokens

- **Phase B / G5:** exact operator response **`approve-phase-b`**, received after the seven exit checks passed and after the six decisions above were presented. Recorded at 2026-12-28T15:50:12.239794+00:00; actor: operator; attesting role: architect. It does not accept ADR-0086, sign off Security, approve a deployed source policy or waive the fresh plan-review.
