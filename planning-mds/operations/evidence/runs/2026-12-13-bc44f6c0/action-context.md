# Action Context

> Seeded by init-run.py. Fill the judgment sections before the first gate.

## Run Identity

- **NEBULA_PRODUCT_ROOT:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **action:** feature
- **contract_effective_date:** 2026-12-05
- **contract_version:** 2026-12-05
- **feature_id:** F0013
- **feature_index_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/features/F0013-insurance-core-gl-ontology
- **feature_slug:** insurance-core-gl-ontology
- **mode:** drift-reconcile
- **product_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **run_folder:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2026-12-13-bc44f6c0
- **run_id:** 2026-12-13-bc44f6c0
- **run_id_prior:** 2026-12-11-b713d54f

## Inputs

- **FEATURE_ID:** F0013 (operator)
- **MODE:** drift-reconcile; **RERUN_OF:** 2026-12-11-b713d54f (operator chose a full rerun)
- **Trigger:** feature-review run `2026-12-13-89b8cdfd`, verdict CONDITIONALLY DONE (0 critical, 1 high, 15 medium, 21 low). The operator asked for all 37 findings to be fixed.
- **Operator decisions (2026-12-13):** FR-OPS-01 is fixed by pushing a baseline tag; the repair is a full rerun; scope is all 37 findings.
- **SLICE_ORDER_SOURCE:** assembly-plan (section "Drift-Reconcile Remediation", RM-01 to RM-12)
- **FEATURE_PATH (archived):** planning-mds/features/archive/F0013-insurance-core-gl-ontology
- **Branch:** fix/F0013-review-remediation from main `85d19c2`

## Assumptions

- `scm.base_ref` is `85d19c2`. The remediation source is committed before G2, and `scm.head_ref` records that commit.
- The shipped releases foundation@1 and insurance-gl@1 stay byte-identical; no new release version is created.
- ADR-0084 acceptance stays an operator decision, requested at G4.

## Scope Boundaries

- F0013 remediation only (RM-01 to RM-11). RM-12, the check-code-quality.py fix, is a framework change on a separate nebula-agents branch; the product's framework pin does not change here.
- The prior approved run `2026-12-11-b713d54f` is read-only and is superseded at G8.

## Lifecycle Stage

- G8 PM closeout (approved; supersedes 2026-12-11-b713d54f)
