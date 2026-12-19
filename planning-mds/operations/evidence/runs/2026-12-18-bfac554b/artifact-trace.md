# Artifact Trace — F0014-document-profile-model run 2026-12-18-bfac554b

## Artifacts Read

- `planning-mds/BLUEPRINT.md`, `docs/agent-instructions.md` (via `project_context.py`)
- `planning-mds/features/F0014-document-profile-model/` (PRD, eight stories, STATUS, README, feature-assembly-plan, document-profile-design.yaml, vocabulary-module-design.yaml, acceptance-criteria-checklist)
- `planning-mds/architecture/decisions/ADR-0085-*.md`, `planning-mds/architecture/feature-assembly-plan.md`
- Plan-review run `2026-12-17-dc5ddcff/README.md`; prior feature run `2026-12-13-bc44f6c0` (format precedent)
- KG: `artifacts/kg-routing.json`, `artifacts/pre-build-graph.json`, hint/blast outputs (`build-hint-*.{json,txt}`, `build-blast-*.txt`)

## Artifacts Created Or Updated

- Run files: `README.md`, `action-context.md`, `gate-decisions.md`, `evidence-manifest.json`, `commands.log`, `lifecycle-gates.log`
- Gate and role reports: `g0-assembly-plan-validation.md`, `g1-runtime-preflight.md`, `g2-self-review.md`, `test-plan.md`, `test-execution-report.md`, `coverage-report.md`, `deployability-check.md`, `g2-deployability-check.md`
- Planning: the feature assembly plan (G0 reconciliation R11–R16), umbrella feature assembly index, the feature STATUS (Story × Role progress) and GETTING-STARTED, the glossary, the examples README and `examples/document-profiles.md`, `planning-mds/api/brain-api.yaml`, five schemas under `planning-mds/schemas/`
- Product source: see `artifacts/diffs/changed-files.txt` (the manifest's `changed_paths`)

## Generated Evidence

- `artifacts/g1-*`, `artifacts/g2-*` (image builds, suites, compile, contracts, lint and types, cases), `artifacts/test-results/` (AJV results, conformance join, F0014 case receipt), `artifacts/coverage/` (engine and neuron coverage JSON, `compute-changed-coverage.py`, `changed-lines.json`), `artifacts/security/` (gitleaks, semgrep, bandit, pip-audit, pnpm audit, dynamic route probes)
- `artifacts/runtime/Dockerfile`: the run-local Docling system-library layer

## External Or Global Evidence References

- None. Frontend scope is regenerated contract snapshots only, with no UI, so no global frontend lane is cited.

## Omissions And Waivers

- None at G2.

## Run Environment (conditional)

- Absolute cwd entries in `commands.log` are the framework and product checkouts under `/home/gajap/uSandbox/repos/nebula/`: the sibling layout required by the framework binding.
