# Action Context

> Seeded by init-run.py. Fill the judgment sections before the first gate.

## Run Identity

- **NEBULA_PRODUCT_ROOT:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **action:** plan
- **contract_effective_date:** 2026-12-05
- **contract_version:** 2026-12-05
- **feature_id:** F0013
- **feature_index_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/features/F0013-insurance-core-gl-ontology
- **feature_slug:** insurance-core-gl-ontology
- **mode:** clean
- **phase:** A+B
- **product_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **run_folder:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2026-12-11-f7db6927
- **run_id:** 2026-12-11-f7db6927

## Inputs

- FEATURE_ID=F0013, PHASE=A+B, FEATURE_MODE=new (operator prompt); NEBULA_PRODUCT_ROOT from the environment, normalized to the absolute path above.
- G1 operator decisions D1–D4 (gate-decisions.md).

## Assumptions

- PM assumptions A1–A10 in the PRD (`planning-mds/features/F0013-insurance-core-gl-ontology/PRD.md#risks--assumptions`), pending operator review at G3.

## Scope Boundaries

- Planning artifacts only: PRD, personas, stories, checklist, STATUS (Phase A); assembly plan, ADR, contracts and kg-source shards (Phase B). No runtime code, migration, feature evidence package or role report.

## Lifecycle Stage

- plan run initialized
- G1 clarification and G2 tracker sync complete; awaiting G3 Phase A approval
