# Security Review Report — F0021 native React shell and OIDC session, run 2026-11-28-47f4da29

- Reviewer: Claude (Sonnet 5.5) / Security Reviewer
- Date: 2026-11-28
- Assessment: PASS WITH RECOMMENDATIONS

## Scope

The BFF (sign-in, session cookie, CSRF and origin checks, renewal, logout, end-session, throttle), the session store and migration 0018, the token cipher, the shell (storage, re-authentication, return routes), the identity-provider configuration (confidential client, invalidation flow) and the e2e composition.

## Threat boundary

Untrusted: every browser request (headers, cookies, query), the callback parameters, the popup messages, other origins, and the network between engine and identity provider. Trusted: the engine process, PostgreSQL, the key ring, the identity provider's signed tokens.

## Controls checked

| Area | Control | Evidence |
|---|---|---|
| Token exposure | Access, refresh and ID tokens exist only server-side, AES-256-GCM encrypted (additional data: row ID, key ID, purpose); the browser holds one opaque 256-bit `__Host-` cookie (Secure, HttpOnly, SameSite=Lax, Path=/, no Domain) | e2e `transport.spec.ts` in both browsers scans cookies, all storage APIs, URLs, response bodies and headers; `test_bff_token_crypto.py`; DB row has ciphertext only |
| Sign-in | PKCE S256, `state`, nonce and a binding cookie, single use across workers, 10-minute lifetime; confidential client over `client_secret_basic`; ID token signature, issuer, audience, expiry, nonce; access-token subject must equal the ID-token subject; every failure writes one authentication event, sets no session cookie and shows a page that reveals no reason | `test_bff_login_callback.py` (10 failure reasons), real-authentik smoke and e2e |
| Return routes | Anchored allowlist, percent-decoded once, `//`, `\`, schemes and control characters refused | unit table, e2e list of ten malicious routes |
| CSRF / origin | Unsafe methods need `X-CSRF-Token` (constant-time digest compare), same-origin `Origin` (Referer fallback) and refuse `Sec-Fetch-Site: cross-site`; no CORS headers; cookie responses `no-store` + `Vary: Cookie` | `test_bff_cookie_path.py` (7 causes × 4 methods) |
| Credential ambiguity | Cookie plus `Authorization` is refused; the shell never sends `Authorization` (lint rule) | tests, lint |
| Session lifecycle | Idle 30 min, absolute 8 h enforced server-side at lookup; renewal serialized by a row lock; failures end the session; logout revokes the held (rotated) refresh token, ends the session and starts the IdP end-session; revocation failure is reported as failure | renewal and logout suites, e2e `refresh` (authentik refuses the revoked token) |
| Throttle | Read-first, bounded writes (limit + 1 events per client per window), `X-Forwarded-For` honoured only from configured proxies, a throttled client triggers no IdP or JWKS call | cookie-path suite (burst, JWKS counter) |
| Audit | Authentication events carry session ID, CSRF cause, and client key only for `rate_limited`; no token, cookie or CSRF value; append-only `session_event` and `authentication_event` | event-payload test, migration test |
| Secrets | No secret committed beyond the existing dev blueprint value; e2e secrets generated per run | gitleaks clean over 167 changed files |
| Authorization | Engine authorization is untouched; the active knowledge base is a preference never read by authorization; denials stay the non-disclosing 404 | route tests, `test_bff_logout_session.py` |

## Scan verdict (I am accountable)

| Class | Run | Result | Judgment |
|---|---|---|---|
| dependency | pip-audit 2.10.1 (75 packages), pnpm audit | 0 vulnerabilities after Playwright was raised from 1.49.1 to 1.65.1 (the audit had reported a high advisory for versions below 1.55.1: browser download without certificate verification) | accepted |
| secrets | gitleaks, filesystem, 167 files | 0 leaks | accepted |
| sast | semgrep, 287 rules, 100 sources | 4 findings, all non-production: two HS256 keys literal in unit-test fixtures (`test_bff_oidc.py`, `test_bff_cookie_path.py`), one interval literal in test SQL, one `urllib` call in `scripts/dev/seed_principals.py` (dev-only helper, URL from its own argument). One earlier production finding (`text()` with an interpolated constant in the renewal lock) was removed by binding the timeout with `set_config` | accepted |
| dast | ZAP API scan of the e2e engine, OpenAPI 0.7.0 | 0 fail, 0 warn, 119 pass (unauthenticated; authenticated behaviour is proved by the suites above) | accepted |

## Findings

- **Critical / High:** none.
- **Medium (fixed in this run):** `GET /auth/login` is open to anyone and every call wrote a `browser_login_attempt` row that was never removed, so a client could grow the table without bound. Fixed: each new attempt purges up to 100 attempts that expired more than an hour ago (`test_expired_attempts_are_purged_in_bounded_batches`). Residual: the rate of attempt creation is not throttled; it is bounded by the purge and by the ingress (F0026).
- **Low:**
  - **SEC-F0021-L1** (low, non-blocking, deferred; owner DevOps, F0026 ingress): The shell is served by `vite preview` in the test composition; production response headers for the shell (`frame-ancestors`/`X-Frame-Options`, a script CSP, HSTS) belong to the F0026 ingress. The popup page and API responses already carry CSP/`nosniff`/`CORP`.
  - **SEC-F0021-L2** (low, non-blocking, deferred; owner Backend, configurable; PM assumption A6): The throttle key is the client address, so users behind one NAT share an allowance (configurable; PM assumption A6).
  - **SEC-F0021-L3** (low, non-blocking, deferred; owner Architect, accepted residual in ADR-0082 D7): `end_session = completed` records a browser return, not an IdP confirmation (accepted residual, ADR-0082 D7).
  - **SEC-F0021-L4** (low, non-blocking, deferred; owner Backend, F0026 retention): Session rows are retained indefinitely until F0026 defines retention; they hold no token after they end.
  - **SEC-F0021-L5** (low, non-blocking, deferred; owner QE, test composition only): The e2e stack disables the throttle's practical limit (500) because one host produces every rejection; the control itself is proved by the engine tests.

## Recommendation

APPROVE. No blocking finding; the Low items are carried to F0026.
