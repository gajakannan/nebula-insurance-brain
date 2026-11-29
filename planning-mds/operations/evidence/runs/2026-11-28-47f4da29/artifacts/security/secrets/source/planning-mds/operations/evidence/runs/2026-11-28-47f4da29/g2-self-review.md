# F0021 G2 — Self-review

- Reviewers: Claude (Sonnet 5.5) as Backend Developer, Frontend Developer, Quality Engineer and DevOps; Architect conformance check
- Date: 2026-11-28
- Run: `2026-11-28-47f4da29`
- Verdict: PASS

Result: PASS

## Scope review

The build covers F0021-S0001 to S0009 as planned: the BFF in the engine (sign-in, cookie request path, CSRF, renewal, logout and end-session, session endpoint, throttle), the React shell and the real-browser proof. AI is out of scope. No change to engine authorization, role grants or route handlers.

## Backend

- [x] Steps 1–6 implemented (migration 0018, `brain_security.bff`, stores, `current_principal` D5 pipeline, `Rejector`, renewal, logout, `/session`).
- [x] Full engine suite on PostgreSQL: only the three `pg_dump` tests that failed at baseline fail (environment, recorded at G1). ruff, ruff format and mypy clean on the CI scope.
- [x] Changed-line coverage 94.5% (`coverage-report.md`).
- [x] Bearer regression suites unchanged and passing (S0002 AC6).

## Frontend

- [x] Shell stack per ADR-0082 D12 (React Router, TanStack Query, Zustand, Tailwind 4, Radix dialog, i18next); one `apiClient`; lint rules forbid web storage and `Authorization`; hygiene on four triggers; popup re-authentication with blocked-request queue; Review Panel rehosted under the flagged route.
- [x] 58 component/unit tests pass; tsc, eslint, build clean; initial JavaScript 167 kB gzip.

## Quality

- [x] Test plan, execution report and coverage report written; every AC mapped.
- [x] Real-browser suite: 28 of 28 pass (Chromium and Firefox), from clean volumes.
- [x] Four scan classes run (`artifacts/security/`); triage in the security review.

## DevOps

- [x] `deployability-check.md`: clean-volume build, start and proof.

## Deviations from the plan (recorded for G3, G5)

1. **No `BRAIN_TEST_ACCESS_SKEW`**: access-token expiry is forced through the database in the e2e suite, so no test-only code path exists in the engine.
2. **`experience/src/review-panel` moved to `src/features/review-panel`** as planned; `api.ts` now uses the shared client.
3. **Contract adoption**: `sources.yaml` gained three resources; the `uri` format became `uri-reference` (the only URI-like format the profile admits).
4. **Throttle scope (ADR-0082 D9)** was clarified: `csrf_rejected` and `ambiguous_credentials` count with other rejections.
5. **AC7 wording (S0005)** was changed to match authentik's real end-session behaviour (Option A). It is a PM-owned requirement and awaits explicit approval at G4/G5.
