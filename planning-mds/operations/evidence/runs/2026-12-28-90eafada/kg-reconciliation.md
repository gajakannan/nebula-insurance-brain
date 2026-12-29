# KG Reconciliation — F0018 Canonical commit service + action authorization (G7)

- Run: `2026-12-28-90eafada`
- Reviewer: Claude / Architect
- Date: 2026-12-29
- Result: PASS

## Binding Delta

The source of truth is `planning-mds/kg-source/**`; `compile.py` regenerated the projections. All bindings are literal code paths, so they stay valid across the G8 archive move.

- **`kg-source/bindings/f0018.yaml`** was a planning shard with contract paths only. It now binds the as-built code of the six F0018 capabilities and the two migrations. Three paths into the feature folder were removed, because the archive move would break them; the feature shard's path covers those documents.
- **Existing records extended** with changed files that had no binding: bitemporal commit, authorization enforcement, credential verification, backup and restore (`f0001.yaml`); delegation, resource scope, authorization decisions, tenancy (`f0002.yaml`); persistence contract (`f0003.yaml`); review attribution (`f0009-planning.yaml`).
- **Stale binding removed:** `engine/apps/api/tests/test_facts_temporal_helpers.py` (`f0008-planning.yaml`); the file was deleted in this feature. The two deleted outbox files of `brain-temporal` were covered by folder patterns only.
- A trial reconcile before this work reported 59 unbound or stale paths. The recorded one reports none.

## Planning Recall

`planning_recall` = **0.1121**: the plan-time slice covered 12 of the 107 existing files that were modified. F0014 had 0.64. This is a poor prediction, and the next feature that changes a shared boundary should not rely on such a slice.

- The slice covered the F0008 temporal paths. It did not reach the row-security cutover, which touches every process that opens a database connection: API dependencies, configuration, sessions, identity, content, jobs, ontology runtime and the neuron worker.
- 95 files were missed. 52 of them are in test folders; they had to run with a governed commit or a real login.
- The complete list of missed files is in `artifacts/kg-reconciliation.json`, `plan_snapshot.planning_recall_detail.missed`. All of them are now bound, except `test_facts_temporal_helpers.py`, which was deleted.

## Canonical Nodes

- **Affirmed, planned to implemented:** the six F0018 capabilities and the six F0018 entities, with notes on what does not work yet (extracted field names, qualifiers, derivation rules).
- **Added:** `migration:f0018-commit-governance` (0021) and `migration:f0018-runtime-isolation` (0022).
- **Rationale:** `adr:0086` governs. It stays **Proposed**: the ADR asks for a separate acceptance by the operator, and the G4 approval did not include one.
- No endpoint, role or end-user permission was added. The new database roles are described in the runtime isolation nodes.

## Validator Results

| Command | Exit | Evidence |
|---|---:|---|
| `compile.py` (`run-gate.py` G7) | 0 | `lifecycle-gates.log` |
| `validate.py --regenerate-symbols --check-symbols --regenerate-decisions --check-decisions` | 0 | `lifecycle-gates.log` |
| `validate.py --check-drift` | 0 | `lifecycle-gates.log` |
| `reconcile.py --base e85b165 --head WORKTREE --plan-snapshot artifacts/pre-build-graph.json --feature F0018` | 0 (complete, no errors) | `artifacts/g7-reconcile.txt`, `artifacts/kg-reconciliation.json` |

`--write-coverage-report` was not run at G7. It follows the archive move at G8.

## Handoff to Closeout

The semantic graph is green and no binding gap is known. At G8 the Product Manager updates the feature shard (status, path), recompiles, writes the coverage report and checks drift. One older document still names the deleted `brain_temporal/outbox.py`: `planning-mds/architecture/nebula-spectral-graph-intelligence-handoff.md`, line 93. It is outside this feature.
