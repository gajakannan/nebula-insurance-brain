# KG Reconciliation — F0014 Document Profile model (G7)

- Run: `2026-12-18-bfac554b`
- Reviewer: Claude / Architect
- Date: 2026-12-19
- Result: PASS

## Binding Delta

The Architect bound the as-built source into the semantic graph. All bindings are code paths only, so they stay stable across the G8 archive move. The source of truth is `planning-mds/kg-source/**`, and `compile.py` regenerated the projections; nothing in `knowledge-graph/*.yaml` was hand-edited.

- **New shard `kg-source/bindings/f0014.yaml`:**
  - `capability:document-profile-release`: profiles, compiler, impact, CLI, release install; seven profile files, five modules, the `insurance-documents@1` lock; profile tests.
  - `capability:document-profile-selection`: `brain_documents` classification/selection/store/audit/errors, job queue, importer and publisher seams, content route, neuron submitter/worker/content workflow/CLI, and their tests.
  - `capability:package-completeness`: completeness, packages, authority, reads, packages route, case command, and their tests.
  - `entity:document-profile`: `document_models.py`.
  - `migration:f0014-document-profiles`: `0020_f0014_document_profiles.py`.
- **Delta pass:** the first reconcile reported one changed source with no binding, `neuron/tests/integration/test_worker_cli_enqueue.py` (`artifacts/g7-reconcile-attempt1.txt`). It is now bound under `capability:document-profile-selection`, and the graph was recompiled.
- Shared files keep their existing F0005/F0012 bindings in addition (`compiler.py`, `submission.py`, `document_worker.py`, …).

Plan snapshot (`artifacts/kg-reconciliation.json`):
- `planning_recall` = 0.6667: 18 of the 27 existing files modified were named by the G0 slice.
- Missed files:
  - `brain_api/app.py` (R11)
  - `routes/content.py`
  - `brain_worker/content_publication.py` (R14)
  - `brain_ontology/impact.py`
  - `scripts/ops/verify_content.py` (revision-stable columns)
  - four tests whose shipped expectations moved: the F0009 route set, the bundle count, 0017 preservation, the CLI enqueue
- Every missed file is now bound or is a test covered by an existing binding.

## Canonical Nodes

- **Affirmed with as-built notes**, Planned → Implemented: `capability:document-profile-release`, `capability:document-profile-selection`, `capability:package-completeness`, `entity:document-profile`, `entity:document-classification`, `entity:document-profile-selection`, `entity:document-package`, `entity:package-completeness-result`.
- **Added:**
  - `migration:f0014-document-profiles`
  - `endpoint:content-artifact-profile-get`, `endpoint:package-completeness-get`
  - `schema:document-profile-authoring-v1`, `schema:document-profile-read-v1`, `schema:package-completeness-v1`
- **Rationale:** `adr:0085` stays the governing rationale. The operator accepted it at G4; its status changes at G8.
- **As-built semantics recorded in the feature design** (CR-F14-04): the added reason codes and the `profile_selection_changed` job reason.

## Validator Results

| Command | Exit | Evidence |
|---|---:|---|
| `compile.py` (via `run-gate.py` G7, then the delta) | 0 | `lifecycle-gates.log`, `artifacts/g7-kg-compile-delta.txt` |
| `validate.py --regenerate-symbols --check-symbols --regenerate-decisions --check-decisions` | 0 | `artifacts/g7-kg-symbols-delta.txt` |
| `validate.py --check-drift` | 0 | `artifacts/g7-kg-drift-delta.txt` |
| `reconcile.py --base 4a00a45 --head WORKTREE --plan-snapshot artifacts/pre-build-graph.json --feature F0014` | 0 (complete, no errors) | `artifacts/g7-reconcile.txt`, `artifacts/kg-reconciliation.json` |

`--write-coverage-report` was not run at G7. It is deferred to G8, after the archive move.

## Handoff to Closeout

The semantic graph is green. At G8 the PM:
- updates the F0014 feature shard's `status` and `path` for the archive move;
- recompiles;
- writes the coverage report after the move;
- checks drift;
- runs the plain `validate.py` last.

No binding gap is known, so closeout should not author shards.
