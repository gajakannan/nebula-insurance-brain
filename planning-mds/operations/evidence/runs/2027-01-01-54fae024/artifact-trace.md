# Artifact Trace — F0015 plan-review run 2027-01-01-54fae024

## Artifacts Read

- `planning-mds/features/F0015-extraction-profile-compiler/**`, ADR-0087, ROADMAP, REGISTRY, `docs/plan-review-checklist.md`
- `brain_ontology/{authoring,compiler,runtime,profiles,impact}.py`, `brain_documents/store.py`, `brain_persistence/runtime_scope.py`, `brain_contracts/result.py`, migration 0022, `test_f0018_runtime_roles.py`
- `brain_ingestion/{document_worker,submission,content_workflow,conversion_recipe,docling_adapter,worker_cli}.py`, `brain_extraction/{graph_evidence,vllm_graph_client}.py`
- `.github/workflows/ci-gates.yml`, `engine/pyproject.toml`

## Artifacts Created Or Updated

- `plan-review-report.md` and the base files of this run

## Generated Evidence

- `artifacts/test-results/`: `loc.py` and `evidence-rule-check.txt`; `tok.py` and `token-budget-check.txt`; `schema-revision-pin.txt`
- `uv lock --dry-run --upgrade-package pypdf`: resolves to 7.4.2; no file changed

## External Or Global Evidence References

None.

## Omissions And Waivers

- Exploratory read-only file reads are listed above, not in `commands.log`.
