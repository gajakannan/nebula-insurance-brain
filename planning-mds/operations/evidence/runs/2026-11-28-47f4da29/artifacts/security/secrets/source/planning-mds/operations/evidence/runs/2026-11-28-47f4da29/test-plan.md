# F0021 Test Plan — Native React shell, OIDC session contract and safe re-authentication

- Role: Quality Engineer
- Reviewer: Claude (Sonnet 5.5) / Quality Engineer
- Date: 2026-11-28
- Run: `2026-11-28-47f4da29`
- Scope: all 55 ACs of F0021-S0001 to S0009. Synthetic development data only (two authentik dev users, one tenant and knowledge base each, ten seeded review items each).

## Strategy

| Layer | Where | What it proves |
|---|---|---|
| Offline unit (engine) | `engine/packages/brain-security/tests/test_bff_*.py`, `engine/apps/api/tests/test_bff_settings.py` | Token cipher and key ring, PKCE, return-route allowlist, cookie attributes, client-key resolution, OIDC client (discovery, code exchange, refresh, revoke, public Host on back-channel), ID-token checks, settings validation |
| PostgreSQL integration | `engine/tests/integration/test_browser_session_store.py`, `test_credential_throttle_store.py`, `test_browser_session_migration.py` | Session lifecycle, single-use login attempts, renewal lock, end-session outcomes, read-first throttle, migration 0018 up/down and append-only events |
| HTTP security (real routes, PostgreSQL, scripted IdP) | `engine/tests/security/test_bff_login_callback.py`, `test_bff_cookie_path.py`, `test_bff_renewal.py`, `test_bff_logout_session.py` | Sign-in/callback and every failure reason, D5 pipeline, CSRF/origin matrix, outcomes by end reason, ambiguity, throttle bound and read-only steady state, coalesced renewal, logout and revocation failures, end-session return, session endpoint, flags |
| Contract | `engine/tests/contract/test_authx_kernel.py`, `scripts/contracts/tests`, `engine/packages/brain-contracts/tests`, `generate.py --check` | `AuthenticationEvent` widening, three new resources in the bundle, OpenAPI 0.7.0 equals the actual routes |
| Regression | Full engine suite | Bearer path unchanged (S0002 AC6), F0007–F0012 behaviour |
| Component/unit (shell) | `experience/src/shell/__tests__/*`, `src/features/review-panel/__tests__/*` | API client, hygiene on four triggers, re-authentication, blocked queue, idle warning, route seam, signed-out page, bootstrap |
| Real browser (Chromium and Firefox) | `experience/e2e/*.spec.ts` via `scripts/e2e/run.sh` | S0009: token absence, single refresh and revoked-token proof, revocation failure, end-session outcomes, principal isolation, return routes, mutation continuity, axe |

## AC to test map

| Story / AC | Test(s) |
|---|---|
| S0001 AC1–AC7 | `test_bff_login_callback.py` (login parameters, cookie attributes, failure matrix, return routes, replaced vs principal-changed, popup pages); `test_bff_routes_cookies_keys.py`; e2e `transport`, `isolation` |
| S0002 AC1–AC6 | `test_bff_cookie_path.py` (reach, CSRF causes × methods, safe methods, outcomes, ambiguity); existing bearer suites unchanged |
| S0003 AC1–AC5 | `test_bff_renewal.py`, `test_browser_session_store.py`; e2e `refresh`; AC6 shell `frame.test.tsx` (idle warning) |
| S0004 AC1–AC7 | `reauth.test.tsx`, `ReviewPanel.test.tsx`; e2e `continuity`, `isolation` |
| S0005 AC1–AC7 | `test_bff_logout_session.py`; shell `hygiene.test.ts`, `app.test.tsx` (signed-out page, poll, cross-tab); e2e `refresh`, `logout` |
| S0006 AC1–AC6 | `test_bff_logout_session.py` (session endpoint, active KB, revision); `frame.test.tsx` |
| S0007 AC1–AC5 | `frame.test.tsx` (flags, lazy, import failure), `app.test.tsx` (registry sync, token param), `check-bundle-budget.mjs`; e2e `continuity` |
| S0008 AC1–AC5 | `test_bff_cookie_path.py` (limit, burst, valid credential served, callback, JWKS), `test_credential_throttle_store.py` |
| S0009 AC1–AC5 | e2e `transport`, `refresh`, `isolation`, `continuity`, `logout`, `a11y` in both browsers |
