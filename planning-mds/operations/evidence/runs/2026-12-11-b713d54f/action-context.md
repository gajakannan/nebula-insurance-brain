# Feature action context

## Run Identity

- NEBULA_PRODUCT_ROOT: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain (environment, explicitly normalized; canonical for all scripts/handoffs).
- Framework: /home/gajap/uSandbox/repos/nebula/nebula-agents.
- FEATURE_ID: F0013; FEATURE_SLUG: insurance-core-gl-ontology.
- RUN_ID: 2026-12-11-b713d54f; MODE: clean; SLICE_ORDER_SOURCE: assembly-plan.
- Feature path: planning-mds/features/F0013-insurance-core-gl-ontology.
- Archive path (future G8 only): planning-mds/features/archive/F0013-insurance-core-gl-ontology.
- RUN_ID_PRIOR/RERUN_OF: null; no completion latest-run.json exists.
- Concurrent run check: no other draft/in-progress feature-completion manifest for F0013. Planning base-run-only history excluded.
- Required prerequisite plan-review: READY in 2026-12-11-20ef65d0; all PR0–PR4 recorded, all PR2 checks pass; one medium source-generation clarification assigned Architect G0.
- Current planning approval: 2026-12-11-55bce0f4; original plan 2026-12-11-f7db6927 superseded.
- SCM baseline: 9cf9de4f817e4d1bdc415dae4f341492314fcfc0; starting branch plan/F0013-phase-b-rework; no source edits at start. This run delivers through WORKTREE, no merge/publication requested.
## Scope Boundaries

- Scope: seven stories/46 ACs; two ontology modules, qualified-money declaration/registry/resolution/answer validation, composed release, examples and CI proofs. No new migration, grant, route, screen, model call or production activation.
## Inputs

- Scope booleans: runtime true for planned engine/ontology content; deployment true for planned CI release checks; frontend true (G2 discovery: generated experience contract snapshots); security_sensitive false because no auth/identity/permission/secrets surface change is currently planned. Security Reviewer is independently required for commit-path invariants; reconcile actual changed paths at G2.
## Lifecycle Stage

- Implementation ordering: architect G0 reconciliation -> DevOps runtime G1 -> backend/ontology/QE/CI delivery -> G2 -> independent Code/Security reviews G3 -> concrete operator approval G4 -> G5–G8.
- G0, G1 and G2 completed successfully. Independent Code Reviewer and Security Reviewer are executing G3 in parallel; G4 operator approval remains pending.

## Assumptions

Approved PRD A1–A10 and plan R1–R4 remain authoritative. No new insurance rule is inferred. Runtime and implementation are unproven until their gates pass.

G2 scope discovery: generated `experience/src/generated/contracts/**` paths force frontend_in_scope=true and a Frontend Developer signoff, even though there is no rendering change. Frontend contract evidence is feature-local. The original G0 no-UI decision remains unchanged.

Resume note (2026-12-12, historical helper defect): before G2 the helper incorrectly labeled the next gate as closeout when only G0/G1 were complete. Raw gate-state.json now records G0/G1/G2 complete; G3 is next. Durable Architect reconciliation decisions are in artifacts/workstate.yaml (plan-story-reconcile), with supporting G0 report/ADR/assembly-plan amendments. No new run or gate skip is authorized by the helper label.

G3 first-cycle finding: Code Reviewer reproduced missing example-validation checks for policy account, scoped policy number and ISO currency membership. Owner DevOps is correcting declared behavior with regression cases; G2 will be rerun after proof refresh. See artifacts/review-code-counterexample.txt.

Current position: G0–G3 passed, including forced G2 revalidation after CR-1 repair. Independent Code Reviewer approved with zero open findings; Security passes with recommendations F0013-SEC-01 (owned maintenance) and F0013-SEC-02 (mandatory G7 graph trace repair). Standard severity policy is ACCEPTABLE. G4 operator response is pending; no approval may be inferred from earlier planning approvals or requests to resume.

Operator approved G4 with the exact response `approve` on 2026-12-12. Continue G4 validation and G5–G8 in this same run; no additional completion approval is pending.

G8 publication sequencing: the explicit typed sequence pauses after prior-manifest patch for latest-run publication, then executes final coverage/drift/evidence/tracker/plain-KG checks. The direct pre-publication G8 probe reported only missing_latest_run_fails because the validator requires the pointer to resolve the run. Follow the declared guarded patch-then-publish procedure; final completion remains conditional on all subsequent checks passing. No validation waiver or earlier effective date is used.

Final position: G0–G8 completed; manifest approved; F0013 archived; latest-run points to 2026-12-11-b713d54f. Operator approval and all required signoffs are recorded. SEC-02 resolved, SEC-01 accepted maintenance due 2026-12-19. No implementation, approval or closeout work remains in this run.
