# Second F0010 plan review — scope lock

- Action: plan-review; read-only-audit; policy 2026-07-11.
- PLAN_SCOPE: feature. TARGET: F0010.
- DIFF_RANGE: omitted; review the full updated package and individually reassess prior findings.
- NEBULA_PRODUCT_ROOT: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain. Source: canonical absolute root reused from the first review and explicitly resolved again.
- Framework: /home/gajap/uSandbox/repos/nebula/nebula-agents.
- FEATURE_SLUG: change-and-retraction-semantics.
- FEATURE_PATH: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/features/F0010-change-and-retraction-semantics.
- PLAN_REVIEW_RUN_ID: 2026-11-29-ef72e359.
- PLAN_REVIEW_RUN_FOLDER: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2026-11-29-ef72e359.
- Prior review: 2026-11-29-af9f9bb4 (5 High and 1 Medium); exact linked report may be read as a list to reassess, never as current artifact authority.
- Linked repair planning run: 2026-11-29-e0dafb48, identified in current STATUS.md. Check raw rework artifacts/approval history as needed without changing them.
- Routing: lookup.py returned exact feature:F0010 and the registry-backed path; artifacts/lookup-F0010.json. Raw plans/code override mappings.
- Scope: all F0010 requirements/stories, contracts/schema/fixtures, semantic examples, architecture/data/workflow/authorization, trackers/KG, dependency interfaces, approvals and buildability. Recheck H-PM1, H-PM2, H-AR1, H-AR2, BC-01 and M-PM1 and look for regression/new readiness gaps.
- Related features are dependency/interface evidence only, not separately reviewed scope.
- Review ownership: Product Manager owns Product Readiness; Architect owns Architecture Readiness; Code Reviewer owns Buildability Challenge. Three parallel lanes provide role sections and PR3 self-review, including exact citations and explicit exclusions.
- Writes: new base evidence run only (plus temporary orchestration helpers). Do not edit product plans/source/KG/trackers/approvals or any feature evidence. No manifest or feature pointer is created. Do not require assembly-plan.md as a planning deliverable.
