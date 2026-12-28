# Action Context

> Seeded by init-run.py. Fill the judgment sections before the first gate.

## Run Identity

- **NEBULA_PRODUCT_ROOT:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **action:** plan-review
- **contract_effective_date:** 2026-12-05
- **contract_version:** 2026-12-05
- **mode:** clean
- **product_root:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
- **run_folder:** /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2026-12-28-6df3cc9a
- **run_id:** 2026-12-28-6df3cc9a

## Inputs

- PLAN_SCOPE: feature; TARGET: F0018. The pasted prompt left both blank; the operator selected F0018 when asked (2026-12-27).
- DIFF_RANGE: omitted; full current planning package, read from the uncommitted working tree on branch `main` (base a9102d9).
- FEATURE_SLUG: canonical-commit-service-and-action-authorization.
- FEATURE_PATH: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/features/F0018-canonical-commit-service-and-action-authorization
- NEBULA_PRODUCT_ROOT source: shell environment, resolved by _product_root.py and passed explicitly afterwards.
- Framework: /home/gajap/uSandbox/repos/nebula/nebula-agents, revision 45c74111d7568f82ec0d806151d12e867f3883dd.
- Plan under review: run 2026-12-27-ac7e0cbd (Phase A+B, G1-G5 complete).

## Assumptions

- Registry F0018 resolves to one folder. KG routing returned status partial, 0 binding gaps and a stale index; it was used for navigation only and raw artifacts govern.
- Existing design files (assembly plan, commit design, database boundaries) are reviewed because the plan supplies them; their existence was not required.

## Scope Boundaries

- Review F0018 requirements, stories, contracts, schemas, design, authorization, ADRs, examples, trackers and KG alignment. Shipped code is read only to test claims the plan makes about existing seams.
- One reviewer session performed the three lanes one after another. They were not run by independent agents.
- Write only this run folder. No plan, KG, tracker, approval, source or feature-evidence edit; no evidence manifest.
- Security has no lane in this action. BRAIN-AUTHORIZATION is assessed by the Architect lane and is not a Security signoff.

## Lifecycle Stage

- PR0-PR4 completed. Verdict NOT READY; repairs routed to owners in plan-review-report.md.
