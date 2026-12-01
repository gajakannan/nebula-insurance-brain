# F0010 Coverage Report

- Role: Quality Engineer
- Reviewer: Claude (Sonnet 5.5) / Quality Engineer
- Date: 2026-11-30
- Run: `2026-11-30-119eb5ab`
- Verdict: PASS (every changed module at or above 89% against the 80% floor)

Result: PASS

Measured on the full engine run ([engine-coverage.json](artifacts/coverage/engine-coverage.json)), before the final decision-audit addition:

| File | Coverage |
|---|---|
| brain_temporal/change_policy.py | 97.8% |
| brain_temporal/commit.py | 90.3% |
| brain_persistence/repositories.py | 95.1% |
| brain_persistence/change_history.py | 92.4% |
| brain_provenance/change_history.py | 89.3% |
| brain_domain/lifecycle.py | 92.9% |

Migration 0019 is not measured by package coverage; `test_f0010_migration.py` exercises upgrade, downgrade, re-upgrade and the refused preflight.
