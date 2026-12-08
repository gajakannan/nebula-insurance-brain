# F0010 remediation coverage

Role: Quality Engineer. Reviewer: Codex. Date: 2026-12-07.
Result: PASS

## Coverage Target And Actual Per Layer

Final working-tree code after all fixes and contract generation was measured in the broad container run. Every changed handwritten executable module exceeds the 80% floor:

| File | Target | Actual |
|---|---|---|
| packages/brain-contracts/src/brain_contracts/lifecycle.py | 80% | 90.62% |
| packages/brain-domain/src/brain_domain/lifecycle.py | 80% | 100.00% |
| packages/brain-persistence/src/brain_persistence/change_history.py | 80% | 92.77% |
| packages/brain-persistence/src/brain_persistence/repositories.py | 80% | 97.49% |
| packages/brain-provenance/src/brain_provenance/change_history.py | 80% | 100.00% |
| packages/brain-temporal/src/brain_temporal/change_policy.py | 80% | 98.92% |
| packages/brain-temporal/src/brain_temporal/commit.py | 80% | 95.06% |

## Raw Artifact Paths

`artifacts/coverage/final-engine.json` contains executed/missing lines and counts. The broad run's complete table is in `artifacts/final-engine-suite-ready-runtime.txt`. Its three Docker-environment failures were unrelated restore drills; targeted retries passed without code edits, as documented in test-execution-report.md. Coverage remains from the complete broad run, not a fabricated merged percentage.

## Feature-Scoped Notes

Generated Pydantic schema models are exercised by shared conformance (576 cases/1728 results); handwritten business modules are listed above. No migration was added or altered. Documentation, CI selection and graph projections are not executable business-layer coverage. The source digest inventory ties the measured final candidate to its working-tree bytes. No coverage waiver is requested.
