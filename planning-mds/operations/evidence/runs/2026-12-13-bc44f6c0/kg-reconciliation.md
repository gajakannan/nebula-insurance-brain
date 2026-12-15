# Knowledge-Graph Reconciliation — F0013 run 2026-12-13-bc44f6c0 (G7)

- Reviewer: Claude / Architect
- Date: 2026-12-14
- Verdict: PASS

## Inputs

- Base: `85d19c240f1e8a48325e526ce2ed4f3d0b90ec8c`.
- Head: WORKTREE, as `reconcile.py` requires (it verifies current source). The worktree's source equals the committed head `1de6d09`: `artifacts/g7-worktree-vs-head-source.txt` lists no source file differing from `1de6d09` under engine, scripts, ontology, schemas, experience, docker or .github.
- G0 snapshot: `artifacts/pre-build-graph.json`, captured at G0 before any source change.
- Machine-readable result: `artifacts/kg-reconciliation.json`, which this report describes as it currently stands.

## Binding Delta

`complete: true`, no errors. All **14** changed source paths resolve to verified bindings:

| Capability | Paths |
|---|---|
| `capability:typed-fact-answer` | `brain_domain/fact_values.py`, `brain_factslots/answers.py` |
| `capability:foundation-ontology-release` | `brain_ontology/compiler.py` |
| `capability:insurance-gl-ontology-release` | `test_f0013_qualifiers.py`, `test_f0013_modules.py`, `engine/tests/integration/test_f0013_gl_release.py` |
| `capability:structural-assertion-admission` | `engine/tests/fixtures/assertions/harness.py` |
| `capability:factslot-identity-resolution` | `engine/tests/integration/conftest.py` (binding added at this G7) |
| `capability:offline-contract-bundle` | `scripts/contracts/installed_probe.py` |
| `capability:semantic-example-validation` | `build_insurance_gl_examples.py`, `insurance_gl_examples.py`, `rdf_values.py`, `tests/test_f0013_examples.py`, `validate_semantic_rdf.py` |

**Planning recall is 0.8462**: 11 of 13 existing source files modified were in the pre-build slice. Missed:
- `engine/tests/fixtures/assertions/harness.py`
- `engine/tests/integration/conftest.py`

Both are test-harness files touched by RM-06 (`BRAIN_REQUIRE_POSTGRES`, password masking). The plan named the CI change but not the fixtures that implement it. `conftest.py` had no binding at all, so this G7 adds it to `capability:factslot-identity-resolution`, beside `engine/tests/fixtures/factslots/harness.py`, in `planning-mds/kg-source/bindings/f0007-planning.yaml`. That capability owns the PostgreSQL FactSlot integration tests this fixture serves. The run's earlier RM-09 bindings (ISO minor-unit data, `brain-domain/pyproject.toml`, generated ontology schema copies, `rdf_values.py`, the lock file and `kg-reproducibility.yml`) are verified present.

Non-source surfaces bound by RM-09 (workflows, Dockerfile lock, data files) are outside `reconcile.py`'s source suffixes. They were checked through `validate.py`, which resolves binding paths.

## Canonical Nodes

No canonical node was added or redefined. Two node notes were corrected in RM-09 (`kg-source/features/F0013.yaml` and `adr:0084` in `kg-source/nodes/adrs/adrs.yaml`). ADR-0084's status change to Accepted (G4 operator decision) is recorded by the PM at the G8 archive checkpoint.

## Validator Results

| Check | Exit | Evidence |
|---|---:|---|
| `run-gate.py --stage G7` (compile; regenerate and check symbols and decisions; check drift) | 0 | `gate-state.json`, `lifecycle-gates.log` |
| `compile.py` after the conftest binding | 0 | `artifacts/g7-kg-compile.txt` |
| `validate.py --regenerate-symbols --check-symbols --regenerate-decisions --check-decisions` | 0 | `artifacts/g7-kg-symbols.txt` |
| `validate.py --check-drift` | 0 | `artifacts/g7-kg-drift.txt` |
| `reconcile.py --base 85d19c2 --head WORKTREE --plan-snapshot ... --feature F0013` | 0 | `artifacts/kg-reconciliation.json` |

No generated `knowledge-graph/*.yaml` was hand-edited. `--write-coverage-report` is deferred to G8, after the (no-op) archive checkpoint.

## Handoff to Closeout

The graph is reconciled and needs no further Architect action. At the G8 archive checkpoint the PM will:
- verify this graph without re-authoring it
- repair the trackers (FR-PM-04/05/07/08)
- record ADR-0084 as Accepted
- update the F0013 feature shard's status and rationale

Then `compile.py` and `--write-coverage-report` run, followed by the plain `validate.py`.

Closeout refresh (G8, 2026-12-14): the tracker shard edits at the archive checkpoint changed the graph fingerprint, so the same reconciliation was re-run unchanged (`artifacts/g8-reconcile-refresh.txt`). The result is identical: complete, 14 of 14 bound, planning recall 0.8462. No source changed.
