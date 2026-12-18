# Artifact Trace — F0014-document-profile-model run 2026-12-17-0595a5ba

> Plan action (A+B, new), base-run-only. No feature evidence package is created at plan.

## Artifacts Read

- `planning-mds/BLUEPRINT.md` (§§0–4.11) and `docs/agent-instructions.md` via `project_context.py --action plan`
- `planning-mds/features/REGISTRY.md`, `ROADMAP.md`, `TRACKER-GOVERNANCE.md`
- `planning-mds/features/F0014-document-profile-model/README.md` (dated amendments 2026-09-15, 2026-09-25, 2026-11-08)
- `planning-mds/kg-source/features/F0014.yaml`, `F0013.yaml`, `F0015.yaml`, `F0065.yaml`
- `planning-mds/architecture/master-blueprint.md` §§7, 8, 28, 78, 83, 96, 106.3, 107.4, 112
- `planning-mds/architecture/data-model.md` (reserved `document_profile`, `document_classification_assertion`)
- ADR-0014, ADR-0039, ADR-0045, ADR-0060 (Rejected), ADR-0063, ADR-0084
- `planning-mds/features/archive/F0013-insurance-core-gl-ontology/` PRD, personas, S0005, STATUS, `general-liability-module-design.yaml` (expected-forms constraint), `insurance-core-module-design.yaml` (`Claim`, `Loss`)
- `planning-mds/features/F0015-…/README.md`, `F0016-…/README.md`, `F0024-…/README.md`, `F0065-…/STATUS.md`
- `planning-mds/schemas/ontology-release-manifest-v1.schema.json` (`artifact_slots.profiles`)
- `planning-mds/examples/source-authority-and-information-state.md` (EX-OWN-002/003), `neurosymbolic-gl/source-package.md`, `commercial-pc-account/source-package.md`, `examples/personas/*.md`
- `planning-mds/kg-source/nodes/roles/roles.yaml`, `nodes/entities/{content-artifact,semantic-interpretation-run,ontology-release}.yaml`
- `engine/migrations/versions/0001_content_and_interpretation.py`, `0017_f0012_ontology_releases.py`; `engine/apps/worker/src/brain_worker/document_delivery.py` (hand-typed profile pair in the job payload)
- `planning-mds/operations/evidence/runs/2026-12-11-f7db6927/gate-decisions.md` (format reference only)
- KG lookup: `scripts/kg/lookup.py F0014 --view routing --run-id 2026-12-17-0595a5ba` → `status: partial`, no routes (planning stub)

## Artifacts Created Or Updated

Phase A (Product Manager):

- `planning-mds/features/F0014-document-profile-model/PRD.md` — created
- `planning-mds/features/F0014-document-profile-model/personas.md` — created
- `planning-mds/features/F0014-document-profile-model/F0014-S0001…S0008-*.md` — created (8 stories, 52 ACs)
- `planning-mds/features/F0014-document-profile-model/acceptance-criteria-checklist.md` — created
- `planning-mds/features/F0014-document-profile-model/STATUS.md` — created (skeleton)
- `planning-mds/features/F0014-document-profile-model/GETTING-STARTED.md` — created (skeleton)
- `planning-mds/features/F0014-document-profile-model/README.md` — updated (status, documents, stories)
- `planning-mds/kg-source/features/F0014.yaml` — updated (minimal stub: `depends_on` + F0013, G1/Phase A notes)
- `planning-mds/BLUEPRINT.md` §3 — F0014 entry and story links
- `planning-mds/features/STORY-INDEX.md` — regenerated
- Run folder: `action-context.md`, `artifact-trace.md`, `gate-decisions.md`

Phase B (Architect):

- `planning-mds/architecture/decisions/ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md` — created (Proposed)
- `planning-mds/features/F0014-document-profile-model/feature-assembly-plan.md` — created
- `planning-mds/features/F0014-document-profile-model/document-profile-design.yaml`, `vocabulary-module-design.yaml` — created
- Story amendments R1–R6 in S0004, S0005, S0006, S0007; STATUS role matrix; README, PRD status lines; BLUEPRINT §4.22
- `planning-mds/kg-source/features/F0014.yaml` (bindings, story mappings; coverage exclusion removed), `kg-source/nodes/adrs/adrs.yaml` (adr:0085), `nodes/capabilities/{document-profile-release,document-profile-selection,package-completeness}.yaml`, `nodes/entities/{document-profile,document-classification,document-profile-selection,document-package,package-completeness-result}.yaml`
- Compiled by `scripts/kg/compile.py`: `knowledge-graph/canonical-nodes.yaml`, `feature-mappings.yaml`, `coverage-report.yaml` (never hand-edited)

Phase B code read (as-built binding): `engine/packages/brain-ontology/src/brain_ontology/{cli,compiler,impact}.py`, `ontology/modules/**`, `ontology/releases/**`, `neuron/packages/brain-ingestion/src/brain_ingestion/{submission,worker_cli,document_worker}.py`, `neuron/packages/brain-extraction/src/brain_extraction/profiles.py`, `profiles/extraction/gl-limits-a.yaml`, `engine/apps/worker/src/brain_worker/document_delivery.py`, `engine/apps/api/src/brain_api/routes/content.py`, `engine/packages/brain-persistence/src/brain_persistence/tenancy.py`, `engine/packages/brain-domain/src/brain_domain/{authx,facts}.py`, `engine/migrations/versions/0011,0017`, `planning-mds/api/brain-api.yaml`, `planning-mds/architecture/SOLUTION-PATTERNS.md`, schemas (assertion-record-v2, scoped-identifier-v1, fact-slot-key-v1, change-reason-policy-v1), `planning-mds/examples/commercial-pc-account/insurance-gl/boundary-cases.json`

## Generated Evidence

- `commands.log`, `lifecycle-gates.log` and `gate-state.json` — written by `run-gate.py` / `init-run.py`.
- `artifacts/test-results/phase-b-trial-compile.json` — plan-time trial compile of the five vocabulary modules (scratch copy; not committed release outputs).

## External Or Global Evidence References

Dependency evidence audit (direct and kernel carry-ins). Each pointer was read from `operations/evidence/features/<feature>/latest-run.json` and the run's `evidence-manifest.json` status checked:

| Feature | Relation | Run | Manifest status |
|---|---|---|---|
| F0004 content artifact model | Direct (`depends_on`) | `2026-10-17-8a6cc79f` | approved |
| F0012 foundation ontology | Direct (`depends_on`) | `2026-11-26-54387a08` | approved |
| F0013 insurance-core GL ontology | Direct (`depends_on`, added at Phase A) | `2026-12-13-bc44f6c0` | approved |
| F0006 assertion plane | Kernel carry-in (schedule-entry admission) | `2026-11-02-5a00b0ff` | approved |
| F0009 provenance and correction lineage | Kernel carry-in (classification correction) | `2026-11-24-08701e37` | approved |
| F0010 change and retraction semantics | Kernel carry-in (change reasons) | `2026-12-07-f3dec3e8` | approved |
| F0011 JSON Schema contract system | Kernel carry-in (offline contracts) | `2026-11-22-885e8734` | approved |
| F0021 React shell and OIDC session | Kernel carry-in (session-authenticated API) | `2026-11-28-47f4da29` | approved |

Downstream consumers (F0015, F0016, F0022, F0023, F0024, F0031, F0066): audit pending; they are not prerequisites and have no runtime evidence. No repo-wide feature-evidence validation was run.

## Omissions And Waivers

None. Plan produces no role reports (g0-*, test-*, code-review-*).

## Run Environment (conditional)

- Absolute cwd: `/home/gajap/uSandbox/repos/nebula/nebula-agents` and `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain` — sibling framework/product checkouts on the operator's workstation; commands are recorded by `run-gate.py`.
