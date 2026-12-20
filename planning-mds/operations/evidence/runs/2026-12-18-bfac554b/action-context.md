# Action Context

> Seeded by init-run.py. Fill the judgment sections before the first gate.

## Run Identity

- **NEBULA_PRODUCT_ROOT:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **action:** feature
- **contract_effective_date:** 2026-12-05
- **contract_version:** 2026-12-05
- **feature_id:** F0014
- **feature_index_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/features/F0014-document-profile-model
- **feature_slug:** document-profile-model
- **mode:** clean
- **product_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **run_folder:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2026-12-18-bfac554b
- **run_id:** 2026-12-18-bfac554b

## Inputs

- FEATURE_ID: F0014 (operator selection, 2026-12-18)
- MODE: clean; SLICE_ORDER_SOURCE: assembly-plan (Build Order steps 1–7)
- NEBULA_PRODUCT_ROOT: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain (source: environment; resolved by `_product_root.py`)
- Framework: nebula-agents `d9bb977594539d94c85db73a36b7ef2123621868` (matches the BLUEPRINT pin)
- Planning inputs: plan run `2026-12-17-0595a5ba`, rework run `2026-12-17-7291e063`, plan review `2026-12-17-dc5ddcff`
- Branch: `feature/F0014-document-profile-model`, created from `plan/F0014-plan-review-rework` at `4a00a45` (operator choice)

## Assumptions

- The operator chose to proceed without a fresh plan-review; G0 reconciles the rework against the four High findings (gate-decisions.md).
- RUN_ID_PRIOR: null (no prior F0014 feature-completion run; no latest-run.json).
- Concurrent-run check: no draft or in-progress F0014 feature-completion manifest exists (init-run lock scan, plus a manual scan of runs/*/evidence-manifest.json).

## Scope Boundaries

- F0014 only: stories S0001–S0008 and the assembly plan with G0 reconciliation R11–R16.
- Excluded: OPEN routes (F0066), extraction templates (F0015), schedule runs (F0016), screens (F0022/F0023), profile workbench (F0031), loss-run predicates.

## Lifecycle Stage

- feature run initialized
