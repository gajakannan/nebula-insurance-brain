# Artifact Trace — F0013-insurance-core-gl-ontology run 2026-12-13-bc44f6c0

## Artifacts Read

- `planning-mds/operations/evidence/runs/2026-12-13-89b8cdfd/feature-review-report.md` (the trigger)
- `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/evidence-manifest.json` and its cited reports (read-only; never modified)
- `planning-mds/features/archive/F0013-insurance-core-gl-ontology/**`; ADR-0084; `planning-mds/BLUEPRINT.md`; ROADMAP, REGISTRY, STORY-INDEX, TRACKER-GOVERNANCE
- Source, tests, CI, Docker and KG shards in `85d19c2..1de6d09`
- nebula-agents: `agents/actions/feature.md`, the generated operator prompt, and the role SKILLs

## Artifacts Created Or Updated

- Source and planning (committed): `c7faf0c`, `737f69e`, `7ba736c` and `1de6d09` (see `changed_paths`). Evidence-only commit `12c7c1c` (feature review). Separate operator-approved redaction `c6b4ad3`, outside FEATURE_ID.
- At G8, outside the source head: `planning-mds/kg-source/bindings/f0007-planning.yaml` (G7 conftest binding), the KG feature shard, the adr:0084 node, the trackers and the archived feature docs.
- This run folder: every report listed in README.md.

## Generated Evidence

Everything is under `artifacts/`:
- `g1-*`, `g2-*`, `build-*`, `g7-*` command outputs
- `test-results/*.xml`, `contracts/**`, `coverage/**`, `security/**`, `diffs/changed-files.txt`
- `kg-reconciliation.json`, `pre-build-graph.json`, `kg-routing.json`

Superseded-head outputs are under `artifacts/head-*/`.

## External Or Global Evidence References

- GitHub Actions main run 49119349473 (attempt 2, all green) after tag `evidence/F0013-base` (RM-01).
- PyPI hashes in `docker/contracts/semantic-rdf-requirements.txt`; registry index digests for the Dockerfile bases; GitHub action commit SHAs, all resolved and recorded in `commands.log`.

## Omissions And Waivers

None required. At G8, the downloaded installation wheels and sdists (`artifacts/contracts/install/**`) and the superseded heads' raw coverage dumps were removed to keep the package near the prior run's size. All of them are reproducible from their commits. The installation result JSON and the superseded heads' changed-line results are kept. The four security scan classes ran on the final head. Semgrep's whole-repository run (supplementary) is kept as `*.fullrepo.sarif` with its triage, and no hit falls in an F0013 path.

## Run Environment (conditional)

`commands.log` uses `{NEBULA_PRODUCT_ROOT}` and `nebula-agents` labels. Container mounts name the product root only through that placeholder.
