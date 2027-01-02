# Action Context

> Seeded by init-run.py. Fill the judgment sections before the first gate.

## Run Identity

- **NEBULA_PRODUCT_ROOT:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **action:** plan-review
- **contract_effective_date:** 2026-12-05
- **contract_version:** 2026-12-05
- **feature_id:** F0015
- **feature_index_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/features/F0015-extraction-profile-compiler
- **feature_slug:** extraction-profile-compiler
- **mode:** clean
- **product_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **run_folder:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2027-01-01-54fae024
- **run_id:** 2027-01-01-54fae024

## Inputs

- PLAN_SCOPE: feature
- TARGET: F0015
- DIFF_RANGE: not supplied; reviewed `main` at `2726666`
- FEATURE_PATH: planning-mds/features/F0015-extraction-profile-compiler

## Assumptions

- The reviewer session also authored the plan. The operator asked for the review here; the limitation is stated in the report.

## Scope Boundaries

- Read-only: only this run folder is written.
- `lookup.py F0015` was used for routing only; raw files decide.
- Product code was read to test the plan's claims, not reviewed for defects.

## Lifecycle Stage

- plan-review run initialized
