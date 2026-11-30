# Gate Decisions — F0010 plan rework 2026-11-29-ca0d0b42 (PHASE=B)

## Gate Decisions

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|------|----------|---------|-----------|-----------|----------|-----------|
| G4 | PASS | Architect | 2026-11-29 | Design repairs compiled; kg compile and --check-drift exit 0 | No | Phase B approval |
| G5 | PASS | Operator (approval token `approve-phase-b`) / Architect | 2026-11-29 | Exit validation green before approval; Phase B rework approved; token and all approval-status edits written before attestation | No | Fresh plan-review before feature action |

## Second plan-review disposition (run 2026-11-29-ef72e359)

- **H-PM3 (approval evidence hash):** run `2026-11-29-e0dafb48` pinned `gate-decisions.md` sha256 `54155c7d…` at its G5 attestation, but its token row was appended afterwards (file now `7ff99fd1…`). Repair by the supported procedure: this run supersedes it through `approve-plan.py`; in this run the approval token and every approval-status edit are written before the checkpoint is attested, and the file is verified unchanged after attestation. The earlier run's history is preserved untouched.
- **H-AR3:** ADR-0083 D2 step 4 binds the successor to the decision's corrected assertion value (value, state, searched scope) with `correction_content_mismatch`; fixtures C19, C20, C22.
- **BC-02:** server-derived `answer_changed` input, distinct from `end_revision`; fixtures C17 vs C21; schema and 22 cases updated.
- No Phase A requirement changed, so no Phase A re-approval is required; ADR-0083 and ADR-0043 stay Proposed.

Decisions: `PASS`, `PASS WITH RECOMMENDATIONS`, `FAIL`, `SKIP`. Blocking values: `Yes` / `No`.

## Approval tokens

- `approve-phase-b` — operator, 2026-11-29. Phase A unchanged (no re-approval required).
