# Action Context

> Seeded by init-run.py. Fill the judgment sections before the first gate.

## Run Identity

- **NEBULA_PRODUCT_ROOT:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **action:** feature
- **contract_effective_date:** 2026-12-05
- **contract_version:** 2026-12-05
- **feature_id:** F0018
- **feature_index_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/features/F0018-canonical-commit-service-and-action-authorization
- **feature_slug:** canonical-commit-service-and-action-authorization
- **mode:** clean
- **product_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **run_folder:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2026-12-28-90eafada
- **run_id:** 2026-12-28-90eafada

## Inputs

- FEATURE_ID F0018; MODE clean; SLICE_ORDER_SOURCE assembly-plan
- Product root from the environment variable `NEBULA_PRODUCT_ROOT`
- Plan-review `2026-12-28-0a3132af`: READY

## Assumptions

- The approved Phase B design is the implementation specification; G0 corrections are R21–R24.
- Work stays uncommitted in the product worktree (`WORKTREE`); the operator has not asked for a commit or push.

## Scope Boundaries

- F0018 S0001–S0010 only. No UI screens, AGE/vector projection, assessment producer, physical purge or production rollout.
- The shared Compose database is not migrated or cut over by this run.

## Lifecycle Stage

- feature run initialized
