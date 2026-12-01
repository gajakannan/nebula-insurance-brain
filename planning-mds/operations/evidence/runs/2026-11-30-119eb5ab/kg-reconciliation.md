# F0010 KG Reconciliation (G7)

- Role: Architect
- Reviewer: Claude (Sonnet 5.5) / Architect
- Date: 2026-11-30
- Run: `2026-11-30-119eb5ab`
- Verdict: PASS

Result: PASS

## G0 prediction vs as-built

The plan predicted bindings for the three planned capabilities plus the existing commit and provenance capabilities. As built, the three capabilities are bound by one new shard; the existing bindings cover the rest.

## Binding Delta

New shard `kg-source/bindings/f0010.yaml` binds the as-built code (code paths only, stable across the G8 archive move):

| Capability | Code | Schemas | Tests |
|---|---|---|---|
| `capability:change-reason-governance` | `change_policy.py`, `commit.py`, `brain_domain/facts.py`, `temporal.py`, migration 0019 | `change-reason-policy-v1` | policy, commit, retraction, eternal, migration tests |
| `capability:lifecycle-event-vocabulary` | `brain_domain/lifecycle.py` | `lifecycle-event-v1` | `test_lifecycle.py` |
| `capability:change-history-reader` | `brain_provenance/change_history.py`, `brain_persistence/change_history.py` | `change-history-result-v1` | `test_f0010_change_history.py` |

The three capability notes were rewritten from "not implemented" to the as-built state. Files already covered by existing capability globs (`commit.py` under the bitemporal commit binding, `routes/facts.py`, `repositories.py`) needed no change. `blast.py` earlier reported `brain_domain/facts.py` unbound; it is now bound.

## Canonical Nodes

No canonical node was added or removed. The three capability nodes (`capability:change-reason-governance`, `capability:lifecycle-event-vocabulary`, `capability:change-history-reader`) had their notes rewritten from planned to implemented; nothing was hand-edited in `knowledge-graph/*.yaml`.

## Validator Results

`compile.py`, `validate.py --regenerate-symbols --check-symbols --regenerate-decisions --check-decisions` and `validate.py --check-drift` all pass ([compile](artifacts/kg/g7-compile.txt), [symbols](artifacts/kg/g7-validate-symbols.txt), [drift](artifacts/kg/g7-drift.txt)). `--write-coverage-report` is deferred to G8 after the archive move. No canonical node was hand-edited; the Architect role edited shards only.

## Handoff to Closeout

The PM verifies this graph at the G8 archive-move checkpoint and runs `--write-coverage-report` after the move. `bindings/f0010.yaml` uses code paths only, so the archive move does not change it.
