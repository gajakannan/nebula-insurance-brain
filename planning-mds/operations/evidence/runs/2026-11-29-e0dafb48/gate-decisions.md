# Gate Decisions — F0010 plan rework 2026-11-29-e0dafb48

## Gate Decisions

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|------|----------|---------|-----------|-----------|----------|-----------|
| G1 | PASS | Product Manager | 2026-11-29 | Operator answered the three plan-review questions: (1) H-PM2 keep A1; (2) BC-01 extend retraction to ETERNAL now; (3) H-PM1 add the schema | No | Phase B repairs H-PM1, H-AR1/AR2, BC-01 design |
| G3 | PASS | Operator (approval token `approve-phase-a`) / Product Manager | 2026-11-29 | Operator approved the Phase A rework (42 ACs) | No | Phase B repairs |
| G4 | PASS | Architect | 2026-11-29 | Rework bindings compiled; change-reason-policy-v1 added to KG; compile and --check-drift exit 0 | No | Phase B approval |
| G5 | PASS | Operator (approval token `approve-phase-b`) / Architect | 2026-11-29 | Exit validation green before approval; Phase B rework approved | No | Fresh plan-review before feature action |

## G1 clarification record

- **H-PM2 (operator: keep A1):** `corrected` to missing stays allowed. Selection rule added as S0001 AC7: `REJECT` decision means `retracted`; `CORRECT` decision means `corrected`; mismatch refused `change_reason_decision_mismatch`.
- **BC-01 (operator: extend to ETERNAL now):** S0003 AC9. Reason policy runs before kind dispatch; unreviewed changed ETERNAL answers stay `eternal_conflict`.
- **H-AR2:** new S0003 AC10 (source closure for copied attestation on every disclosing read).
- **H-AR1:** S0005 AC6 reworded; mandatory AuthX audit excluded from the zero-write counters.
- **H-PM1 (operator: add schema):** S0006 AC2 text unchanged; Phase B adds `change-reason-policy-v1` and fixtures.
- **M-PM1:** stale STATUS checkbox ticked.
- AC count 39 to 42. Requirement changes are limited to PM-owned clarifications of approved intent; approval history of `2026-11-29-010bdb00` is preserved and will be superseded only by approve-plan.

Decisions: `PASS`, `PASS WITH RECOMMENDATIONS`, `FAIL`, `SKIP`. Blocking values: `Yes` / `No`.

## Approval tokens

- `approve-phase-a` — operator, 2026-11-29.
- `approve-phase-b` — operator, 2026-11-29 (row and token written after the G5 attestation run because of a scripting error; the checkpoint attestation hash covers the file before this line).

## Phase B rework log

- **H-PM1:** `change-reason-policy/v1` schema (rules table, 13 refusal codes, evaluation-case shape) plus `contract-examples.json` (1 positive policy, 18 cases, negatives verified); inventory entry added; S0006 AC2 text unchanged.
- **H-PM2:** ADR-0083 D1 selection rule and D2 decision-action check; EX-CHG-005; fixtures C03-C06. A1 unchanged.
- **H-AR1:** ADR-0083 D5, assembly plan Step 4 and proof gate 6 state zero canonical/domain/learning writes with mandatory AuthX audit excluded and an audit-failure case.
- **H-AR2:** ADR-0083 D4a source closure (depth 8, cycle-safe, three integration points) and assembly plan integration; S0003 AC10; EX-CHG-007.
- **BC-01:** ADR-0083 D3a policy before kind dispatch, ETERNAL whole replacement, fixed precedence; S0003 AC9; fixtures C15-C17. F0012 approved pointer verified at `features/F0012-foundation-ontology/latest-run.json`.
- **M-PM1:** ticked in STATUS.
- Not repeated as a decision: ADR-0083 and ADR-0043 stay Proposed; ADR-0078 D8 text unedited.
