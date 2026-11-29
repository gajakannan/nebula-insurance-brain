# F0021 Coverage Report

- Role: Quality Engineer
- Date: 2026-11-28
- Run: `2026-11-28-47f4da29`

## Changed executable code

| Area | Measure | Result | Evidence |
|---|---|---|---|
| Engine (24 changed or new source files) | changed executable lines covered | **94.5%** (1420 of 1502) | `artifacts/test-results/changed-line-coverage-engine.json`, `engine-coverage.json` |
| Shell and rehosted panel (`experience/src`) | vitest v8 coverage | 87.2% statements, 77.4% branches, 90.2% lines over all files; `shell/session` 92.5% lines, `shell/api` 94.3%, `shell/routes` 94.7%, `shell/pages` 87.5%, `shell/components` 84.7% | `artifacts/test-results/g2-step7-experience.txt` |

Both are above the 80% threshold. Lowest engine files: `verification.py` 6 of 8 (`knows_signing_key` fallbacks), `id_token.py` 45 of 56 (key-source error paths), `bff.py` 30 of 36 (`build_bff` composition, exercised by the e2e stack only).

## Not measured by line coverage

The e2e specs (Chromium and Firefox) exercise the composition (`build_bff`, back-channel JWKS, the Vite proxy) against real authentik; they are counted in the test execution report, not in these percentages.
