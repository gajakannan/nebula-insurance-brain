# Action Context

> Seeded by init-run.py; judgment sections filled by the Product Manager and Architect.

## Run Identity

- **NEBULA_PRODUCT_ROOT:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **action:** plan
- **contract_effective_date:** 2026-12-05
- **contract_version:** 2026-12-05
- **feature_id:** F0014
- **feature_index_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/features/F0014-document-profile-model
- **feature_slug:** document-profile-model
- **mode:** clean
- **phase:** A+B
- **product_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **run_folder:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2026-12-17-7291e063
- **run_id:** 2026-12-17-7291e063

## Inputs

- FEATURE_ID=F0014, PHASE=A+B, FEATURE_MODE=existing. Operator request: review plan-review report `2026-12-17-dc5ddcff` (CONDITIONALLY READY; 0 Critical, 4 High) with the owning roles and carry out the plan action that resolves it.
- Reworks plan run `2026-12-17-0595a5ba` (Phase A+B approved, merged as PR #88). Findings: PM-01, PM-02 (Product Manager + Architect), ARCH-001 (Architect + PM + Backend + AI), ARCH-002 (Architect + Security + PM).
- Operator decisions D5–D8 answered at G1 in this conversation (all four recommended options).

## Assumptions

- The four High findings were re-verified against raw artifacts and code before any edit (gate-decisions.md, "Plan-review findings and dispositions"). No finding was rejected.
- PHASE=A+B because PM-01, PM-02 and ARCH-002 need new acceptance criteria (Phase A) and all four need design changes (Phase B). AC count changes from 52 to 57: S0005 AC8 and S0006 AC8–AC11 are new; S0004 AC5, S0005 AC3, S0007 AC3, S0008 AC1–AC2 are amended.
- Earlier decisions D1–D4, D3a, D3b, assumptions A1–A13 and amendments R1–R6 stand. R2 is narrowed by D7 (the `EXTRACTION_PROFILE_UNBOUND` rejection is retired).
- No plan-review risk acceptance is needed if this rework is approved; the next step is a fresh plan-review.

## Scope Boundaries

- F0014 planning artifacts (PRD, stories, checklist, STATUS, README, GETTING-STARTED, assembly plan, profile design), ADR-0085 (stays Proposed), BLUEPRINT F0014 entries, F0014 kg-source shards and compiled projections. No runtime code, migration, contract or schema is written at plan.
- The plan-review run `2026-12-17-dc5ddcff` and the original plan run `2026-12-17-0595a5ba` are not edited; approve-plan.py records supersession.
- F0015/F0016 boundaries hold: content-only jobs create no interpretation run; schedule runs are F0016's.

## Lifecycle Stage

- G1 and G2 complete; awaiting the operator's Phase A re-approval at G3.
