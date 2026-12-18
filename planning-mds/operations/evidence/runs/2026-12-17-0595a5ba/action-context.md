# Action Context

> Seeded by init-run.py. Fill the judgment sections before the first gate.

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
- **run_folder:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2026-12-17-0595a5ba
- **run_id:** 2026-12-17-0595a5ba

## Inputs

- FEATURE_ID=F0014, PHASE=A+B, FEATURE_MODE=new (operator prompt); NEBULA_PRODUCT_ROOT from the environment.
- Existing `F0014-document-profile-model/README.md` (reserved identifier with dated amendments) and shard `kg-source/features/F0014.yaml` (planned, coverage-excluded stub).
- G1 operator decisions D1, D2, D3, D3a, D3b, D4 (gate-decisions.md).

## Assumptions

- PM assumptions A1–A13 in `PRD.md` §Risks & Assumptions, for operator review at G3.
- ADR-0039 and ADR-0045 remain Proposed; F0014 supplies part of their evidence.

## Scope Boundaries

- Planning artifacts only: PRD, personas, stories, checklist, STATUS/GETTING-STARTED skeletons (Phase A); assembly plan, ADRs, contracts and kg-source bindings (Phase B).
- No implementation, no feature evidence package, no role reports, no `current-run.json`.
- FEATURE_MODE=new: only README.md existed; its amendments are preserved and the stories table filled. Nothing was overwritten.

## Lifecycle Stage

- plan run initialized
- G1–G4 passed; Phase A approved (`approve-phase-a`) and Phase B approved (`approve-phase-b`) 2026-12-18; final G5 publication
