# F0010 Test Execution Report

- Role: Quality Engineer
- Reviewer: Claude (Sonnet 5.5) / Quality Engineer
- Date: 2026-11-30
- Run: `2026-11-30-119eb5ab`
- Verdict: PASS

Result: PASS

| Suite | Result | Artifact |
|---|---|---|
| F0010 suites (retraction, eternal, history, migration), F0008 temporal commit and kind activation, brain-temporal, brain-domain, brain-contracts | 1019 passed | [f0010-suites.txt](artifacts/test-results/f0010-suites.txt) |
| Contract conformance (`check.py`) | pass, 564 cases, 0 mismatches | commands.log |
| `generate.py --check` | pass | commands.log |
| Full engine suite | 2123 passed, 52 skipped; 106 failed and 131 errors, all in `tests/security/*` | [full-engine-summary.txt](artifacts/test-results/full-engine-summary.txt) |

The `tests/security/*` failures are environmental (shared development database at 0015) and reproduce on an unmodified tree. The full run preceded the final decision-audit change; the F0010 suites were re-run after it and after the CR-M1/CR-M2 tests were added (1019 passed). Ruff and mypy are clean.

## Frontend

`frontend_in_scope` is true only because generated contract assets under `experience/src/generated/contracts/v1` changed (three new schema files plus regenerated manifest, OpenAPI snapshot and UI metadata). No component, route or page changed. The AJV conformance run over those assets is part of `scripts/contracts/check.py` (564 cases, 0 mismatches). No feature-level frontend test is applicable.
