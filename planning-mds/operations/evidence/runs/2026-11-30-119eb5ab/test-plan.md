# F0010 Test Plan — Change/retraction semantics

- Role: Quality Engineer
- Reviewer: Claude (Sonnet 5.5) / Quality Engineer
- Date: 2026-11-30
- Run: `2026-11-30-119eb5ab`
- Scope: ACs of F0010-S0001 to S0006; synthetic data only.

| Layer | Where | Proves |
|---|---|---|
| Policy unit | `brain-temporal/tests/test_change_policy.py` | 22 shared cases, refusal-code set, enum agreement |
| Service unit | `test_change_commit.py` | ETERNAL C15–C17/C21/C22, content binding, legacy and reserved refusals |
| Lifecycle unit | `brain-domain/tests/test_lifecycle.py` | four events, substitution refusals |
| PostgreSQL | `tests/integration/test_f0010_retraction.py` | EX-CHG-002/003, refusal matrix, source closure, replay, rollback, race, decision audit |
| PostgreSQL | `test_f0010_change_history.py` | S0005 AC1–AC6 |
| PostgreSQL | `test_f0010_migration.py` | S0006 AC1, three-way enum agreement |
| Contract | `scripts/contracts/check.py`, `generate.py --check` | 564 cases, 0 mismatches |
| Regression | full engine suite | F0007/F0008/F0009/F0012 unchanged except listed amendments |

AC map: S0001 AC1–AC7 policy unit and matrix; S0002 AC1–AC7 retraction/correction tests (AC3 retained guard in existing F0008 tests); S0003 AC1–AC10 retraction tests plus closure; S0004 AC1–AC6 lifecycle unit plus schema cases; S0005 AC1–AC6 history tests; S0006 AC1–AC6 migration, contract, regression, coverage.
