# Artifact Trace — F0014-document-profile-model run 2026-12-17-7291e063

> Plan action (A+B, existing; rework after plan review `2026-12-17-dc5ddcff`), base-run-only. No feature evidence package is created at plan.

## Artifacts Read

- `planning-mds/operations/evidence/runs/2026-12-17-dc5ddcff/plan-review-report.md`, `README.md`, `action-context.md`, `gate-decisions.md` (the findings under rework)
- `planning-mds/operations/evidence/runs/2026-12-17-0595a5ba/gate-decisions.md`, `artifact-trace.md`, `evidence-manifest.json` (run being reworked)
- `planning-mds/operations/evidence/runs/2026-12-11-55bce0f4/` gate decisions, action context and manifest (F0013 rework precedent; format reference only)
- All F0014 feature files: PRD, eight stories, acceptance checklist, STATUS, README, GETTING-STARTED, `feature-assembly-plan.md`, `document-profile-design.yaml`
- `planning-mds/architecture/decisions/ADR-0085-…md`; `planning-mds/BLUEPRINT.md` (F0014 §3 entry, §4.22)
- `planning-mds/kg-source/features/F0014.yaml`; `kg-source/nodes/capabilities/{document-profile-selection,package-completeness}.yaml`
- Code verifying the findings: `neuron/packages/brain-ingestion/src/brain_ingestion/{submission,document_worker,content_workflow}.py`, `engine/apps/worker/src/brain_worker/document_delivery.py` (`_register_artifact`, `register_document_artifact`), `engine/packages/brain-security/src/brain_security/execution.py` (`decide` over keys), `neuron/packages/brain-extraction/src/brain_extraction/graph_interpretation.py` (`PIPELINES`)
- Framework: `agents/ROUTER.md`, `agents/agent-map.yaml`, `agents/actions/{plan,plan-review}.md`, `agents/actions/spec/plan.yaml`, `agents/architect/SKILL.md`
- KG lookup before edits: `scripts/kg/lookup.py F0014 --view routing --run-id 2026-12-17-7291e063` → `artifacts/retrieval/lookup-routing-F0014-pre-edit.json` (0 binding gaps, index complete, partial output with omitted routes)

## Artifacts Created Or Updated

Phase A (Product Manager):

- `F0014-S0004…S0008` stories: S0005 AC8 and S0006 AC8–AC11 added; S0004 AC5, S0005 AC3, S0007 AC3, S0008 AC1–AC2 amended; edge cases, interaction contracts, dependencies and assumption references updated (57 ACs)
- `PRD.md`: rework decisions D5–D8, scope items 5–6, AC overview, data requirements, success criteria, A5, A7, story table
- `acceptance-criteria-checklist.md`: 57 rows
- Approval status lines: PRD, STATUS, README, BLUEPRINT §3

Phase B (Architect):

- `feature-assembly-plan.md`: Build Order, Existing/New code rows, migration 0020 DDL (`job_mode`, `classification_corrected` cause, `cause_classification_id`, deferred member trigger), Steps 4–6, mutation traceability, proof map, rework reconciliation R7–R10, risks, role matrix
- `document-profile-design.yaml`: reason codes, job modes, package rules, declarations cardinality, trigger conflict
- `ADR-0085` (stays Proposed): D4–D6, Consequences, Alternatives, Acceptance
- `STATUS.md` (Phase B line, signoff reasons), `README.md`, `GETTING-STARTED.md`, BLUEPRINT §4.22
- kg-source: `features/F0014.yaml` (affects, notes, rationale, S0004–S0007 mappings), `nodes/capabilities/{document-profile-selection,package-completeness}.yaml`
- Compiled by `scripts/kg/compile.py` (never hand-edited): `knowledge-graph/canonical-nodes.yaml`, `feature-mappings.yaml`, `coverage-report.yaml`, the `ROADMAP.md` generated region

## Generated Evidence

- `commands.log`, `lifecycle-gates.log`, `gate-state.json` — written by `run-gate.py` / `init-run.py`
- `artifacts/retrieval/lookup-routing-F0014-pre-edit.json`, `lookup-routing-F0014-post-edit.json` — routing receipts before and after the shard edits
- `artifacts/test-results/plan-readiness.txt` — `scripts/validation/validate_plan_readiness.py --plan-scope feature --target F0014`: pass, no findings
- `artifacts/diffs/changed-files.txt` — working-tree diff against `main` (20cd32e)
- `artifacts/kg-generation-receipts.jsonl` — compile receipts

## External Or Global Evidence References

Dependency evidence audit, re-read 2026-12-17 from `operations/evidence/features/<feature>/latest-run.json`; unchanged since run `2026-12-17-0595a5ba`:

| Feature | Relation | Run | Manifest status |
|---|---|---|---|
| F0004 content artifact model | Direct; D7 reuses its parse-once conversion | `2026-10-17-8a6cc79f` | approved |
| F0012 foundation ontology | Direct | `2026-11-26-54387a08` | approved |
| F0013 insurance-core GL ontology | Direct | `2026-12-13-bc44f6c0` | approved |
| F0006 assertion plane | Kernel carry-in | `2026-11-02-5a00b0ff` | approved |
| F0009 provenance and correction lineage | Kernel carry-in | `2026-11-24-08701e37` | approved |
| F0010 change and retraction semantics | Kernel carry-in | `2026-12-07-f3dec3e8` | approved |
| F0011 JSON Schema contract system | Kernel carry-in | `2026-11-22-885e8734` | approved |
| F0021 React shell and OIDC session | Kernel carry-in | `2026-11-28-47f4da29` | approved |

Downstream consumers (F0015, F0016, F0022, F0023, F0024, F0031, F0066): audit pending. No repo-wide feature-evidence validation was run.

## Omissions And Waivers

- `token-usage.json` — not produced; per-run token telemetry is not captured by this plan session (counters null, not zero). Mirrored in the manifest `omissions[]`.
- The seeded manifest's feature-run placeholders (`g0-assembly-plan-validation.md` gate result, `feature/F####-{slug}` head ref, QE/Code Reviewer roles) were replaced with plan-run values before publication. This is the same `init-run.py --action plan` defect recorded in F0013 rework run `2026-12-11-55bce0f4`.

## Run Environment (conditional)

- Absolute cwd: `/home/gajap/uSandbox/repos/nebula/nebula-agents` and `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. These are sibling framework/product checkouts on the operator's workstation; `run-gate.py` records the commands.
