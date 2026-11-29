# ADR-0082: BFF Session Runtime and Shell Foundation

## Status

- [ ] Proposed
- [x] Accepted
- [ ] Superseded
- [ ] Rejected

**Date:** 2026-11-27
**Accepted:** 2026-11-29 by the operator, on the proof map in [`adr-acceptance-proposal.md`](../../operations/evidence/runs/2026-11-29-9c1e5b7a/adr-acceptance-proposal.md), after F0021 feature run `2026-11-28-47f4da29` merged to `main` as `acde3cf` (#72). ADR-0051 is accepted in the same decision.
**Deciders:** Architect (F0021 plan run `2026-11-27-6cda122a`); operator decisions D1–D4 at G1 and Phase A approval `approve-phase-a` (2026-11-27)
**Refines:** [ADR-0051](ADR-0051-browser-session-and-revocation-contract.md) (Accepted 2026-11-29; decision recorded 2026-11-08). ADR-0051 D1–D6 are unchanged; this record fixes the runtime choices ADR-0051 leaves to F0021. Uses [ADR-0049](ADR-0049-shared-identity-and-verified-principal-boundary.md) for verification and principal resolution and [ADR-0072](ADR-0072-observatory-is-a-read-only-projection.md) for the route seam F0067 inherits.
**Plan approval:** Phase B approved 2026-11-27 by operator token `approve-phase-b` (approves the plan, not formal ADR acceptance).
**Plan-review rework:** run `2026-11-28-831962b8` resolves plan review `2026-11-27-d1148686` (ARCH-01 in D3/D5, ARCH-02 in D5/D6, ARCH-03 in D7, BUILD-01 in D4, BUILD-02 in D9); approved 2026-11-28 by operator token `approve-phase-b` (plan approval, not ADR acceptance).
**Feature:** [F0021](../../features/archive/F0021-native-react-semantic-shell-and-oidc-session/README.md); [assembly plan](../../features/archive/F0021-native-react-semantic-shell-and-oidc-session/feature-assembly-plan.md).

## Context

ADR-0051 chose a same-origin backend-for-frontend (BFF) with an opaque cookie, server-held tokens, CSRF and origin checks, coalesced renewal, upstream revocation and cache hygiene. It is accepted only when master blueprint section 121.2 items 8 and 9 pass against the real flow. F0021 Phase A (nine stories, 55 ACs) fixed the business rules: 30-minute idle and 8-hour absolute limits (D1), the shell scope with the rehosted Review Panel (D2), popup re-authentication with explicit re-confirmation (D3), and 20 rejected credentials per client per 60 seconds (D4). The engine today has one credential path: a bearer token verified by `OidcJwksVerifier`, resolved by the F0002 `PrincipalResolver`, with rejections written to `authentication_event`. The authentik dev provider `brain` is a public client, and the experience app is a proof page that takes a token in its URL.

## Decision

### D1. Placement: inside the engine API process, behind one public origin

- The BFF is a module of `brain_api` (routes `auth.py`, `session.py`) and `brain_security.bff`, not a separate service. It reuses the verifier, principal resolver, authentication-event sink and authorization composition, and tokens never cross a process boundary.
- One public origin serves the shell at `/` and the API under `/api/`. The front strips `/api` before the engine: the Vite dev server and `vite preview` proxy locally; the production ingress is F0026. Engine routes keep their current paths (`/reviews/*`, `/content/*`, `/facts/*`, `/health`). New BFF routes: `GET /auth/login`, `GET /auth/callback`, `POST /auth/logout`, `GET /auth/end-session/return`, `GET /session`, `PUT /session/active-knowledge-base`.
- Settings: `BRAIN_PUBLIC_ORIGIN` (exact scheme://host[:port]), `BRAIN_PUBLIC_API_PREFIX` (default `/api`), `BRAIN_OIDC_CLIENT_SECRET` (required to enable the BFF; no default), `BRAIN_OIDC_BACKCHANNEL_URL` (optional base URL for server-to-IdP calls; defaults to the issuer's origin), `BRAIN_SESSION_KEYS` (key ring, D3), `BRAIN_TRUSTED_PROXIES` (CIDR list, D9), `BRAIN_THROTTLE_LIMIT` and `BRAIN_THROTTLE_WINDOW_SECONDS` (D9). Without `BRAIN_OIDC_CLIENT_SECRET` and `BRAIN_SESSION_KEYS` the BFF routes are not mounted and the cookie path is off; the bearer path is unchanged either way.

### D2. One confidential OIDC client

- The authentik provider `brain` becomes **confidential** (client authentication `client_secret_basic`), keeping issuer `http://localhost:9010/application/o/brain/`, audience `brain`, `sub_mode: user_username` and the identity profile's `human_clients: [brain]`. One issuer and audience keep one principal per person across the bearer path and the shell.
- Redirect URIs (strict): `http://localhost:5173/api/auth/callback` (dev) and `http://localhost:4173/api/auth/callback` (built shell for S0009); no end-session return URI is registered because authentik does not validate one. The stale `http://localhost:8100/auth/callback` is removed. The provider's invalidation flow is the custom `nebula-brain-invalidation` (D7): `default-provider-invalidation-flow` has no stages and does not end the authentik session, and `default-invalidation-flow` ends it but never returns to the BFF. Access tokens stay at 5 minutes; refresh tokens are rotated on every refresh grant (verified at feature G0 against authentik 2026.2).
- The dev client secret is a dev-only value in the dev blueprint, like the existing dev passwords; dev ROPC helpers (`scripts/dev/seed_principals.py`, test token fixtures) send it. Production secrets come from the deployment secret store (F0026).
- Authorization requests use code flow, `response_type=code`, PKCE `S256` (43-byte-entropy verifier), 256-bit `state`, 256-bit `nonce`, scopes `openid profile email offline_access tenant_id`.

### D3. Server-side session store in PostgreSQL (migration 0018)

- `browser_login_attempt`: state digest (unique), browser-binding digest, encrypted PKCE verifier, nonce digest, mode (`redirect`/`popup`), popup correlation reference, sanitized return route, `prompt_login`, created/expires (10 minutes)/consumed timestamps. Consumption is one conditional `UPDATE … WHERE consumed_at IS NULL AND expires_at > now() RETURNING`, so a state is single-use across workers.
- `browser_session`: session reference (UUID, never the cookie), cookie digest (unique SHA-256 of the cookie secret), principal, issuer and subject, display name, created, last activity, idle and absolute deadlines, access-token expiry, encrypted token bundle and key ID, renewal count, CSRF digest and encrypted CSRF secret, active tenant and knowledge base (composite FK to `knowledge_base(id, tenant_id)`), ended timestamp and end reason.
- `session_event` (append-only, same trigger pattern as migration 0007): session created, replaced, renewed, renewal failed, ended (idle, absolute, principal change, principal disabled), logout with revocation and end-session outcomes, active knowledge-base change.
- `credential_rejection_window` (mutable counter rows, D9).
- `tenant.display_name` and `knowledge_base.display_name` (nullable text, expand-only) give the shell server-owned names.
- Tokens and the PKCE verifier are encrypted with AES-256-GCM; additional data = row ID + key ID + purpose (`tokens`, `csrf`, `pkce`). `BRAIN_SESSION_KEYS` is an ordered `kid:base64key` list; the first key encrypts, all keys decrypt, so keys rotate without ending sessions. The CSRF secret uses the same key ID as the token bundle and is re-encrypted with it on every token write (sign-in, renewal). Ending a session sets both ciphertexts to NULL; the CSRF digest stays for the ended-session logout rule (D7).

### D4. Cookies

- Session cookie `__Host-nebula_session`: 256-bit random value (base64url), `Secure`, `HttpOnly`, `SameSite=Lax`, `Path=/`, no `Domain`, no `Max-Age` (the server enforces lifetime). Only its SHA-256 digest is stored.
- Login-binding cookie `__Host-nebula_login`: same attributes, `Max-Age=600`; its digest is stored on the login attempt and must match at the callback (login CSRF and fixation defence). It is cleared at the callback.
- `SameSite=Lax`, not `Strict`: the callback is a top-level navigation from authentik, and `Strict` drops the binding cookie there and the session cookie on the first navigation after it. CSRF is enforced by D5, not by `SameSite`.
- Local development relies on `http://localhost` being a secure context, where Chromium and Firefox accept `Secure` cookies; S0009 runs in both Chromium and Firefox and both must pass (feature G0 confirms Firefox's `__Host-` handling on `http://localhost`; if it refuses, both browsers run under the HTTPS profile below). Safari needs the optional HTTPS profile (Vite `server.https` with a locally trusted certificate and `BRAIN_PUBLIC_ORIGIN=https://localhost:5173`). There is no insecure-cookie switch.

### D5. Cookie request path and CSRF

For every request to an engine or BFF route, in order:

1. A session cookie together with an `Authorization` header → `400 ambiguous_credentials`; nothing else runs.
2. Bearer only → today's path, unchanged.
3. Cookie: look up the cookie digest in `browser_session` (the only read before verification). The outcome follows the session state, not which request ended it:
   - live and within both deadlines → continue;
   - live but past the idle or absolute deadline → end it (`idle_timeout` / `absolute_timeout`), `401 session_expired`;
   - already ended with `idle_timeout`, `absolute_timeout` or `renewal_failed` → `401 session_expired`, for as long as the row exists (row retention is F0026), so a later request, another tab or a waiter that loses the race to a background poll still gets the recoverable outcome;
   - already ended with `logout`, `replaced`, `principal_changed`, `principal_disabled` or `principal_mismatch`, or digest unknown → `401 unauthenticated`.
   The `authentication_event` reason is `session_expired` for the recoverable cases and `session_unknown` otherwise.
4. Unsafe methods (`POST`, `PUT`, `PATCH`, `DELETE`): reject with `403 csrf_rejected` when `Sec-Fetch-Site: cross-site`; when `Origin` is present and is not `BRAIN_PUBLIC_ORIGIN`; when `Origin` is absent and the `Referer` origin is missing or different; or when `X-CSRF-Token` is missing or its SHA-256 differs from the session's digest (constant-time). The cause goes to `authentication_event` (`csrf_rejected`). No handler or write runs.
5. Renewal when needed (D6).
6. Verify the access token with the existing verifier and resolve the principal with the existing resolver. A principal different from the session's, or disabled, ends the session and returns `401 unauthenticated`.
7. Unless the request carries `X-Nebula-Activity: background`, extend the idle deadline (written at most once per 30 seconds).

The CSRF token is 256 random bits per session, created with the session. The server stores its SHA-256 digest (for constant-time validation) and the secret itself encrypted under the session key ring (D3), so every `GET /session` for the same live session, from any worker, tab or page reload, returns the same token; it is never rotated per read. It appears only in the `GET /session` body and is held in page memory. A new session (sign-in or re-authentication) gets a new token, and the previous session's token stops validating because its session has ended. Responses to cookie requests and all `/auth` and `/session` responses carry `Cache-Control: no-store` and `Vary: Cookie`; no CORS headers are added.

Stable outcomes: `401 unauthenticated`, `401 session_expired`, `403 csrf_rejected`, `400 ambiguous_credentials`, `429 rate_limited`, and the engine's existing non-disclosing `404` for denials. New `AuthenticationReason` values: `session_unknown`, `session_expired`, `renewal_failed`, `principal_mismatch`, `state_invalid`, `binding_mismatch`, `nonce_mismatch`, `idp_error`, `code_exchange_failed`, `csrf_rejected`, `ambiguous_credentials`, `rate_limited`.

### D6. Coalesced renewal with a row lock

- Renewal margin: 60 seconds before the access token expires, within the verifier's existing leeway for clock skew.
- The renewing request opens a separate short transaction, `SELECT … FOR UPDATE` on the session row (`lock_timeout` 15 s), and re-reads the expiry after acquiring the lock. If another request already renewed, it proceeds; otherwise it makes the refresh-token grant (5 s timeout, one retry after 500 ms for network errors or 5xx only), stores the returned tokens (a rotated refresh token replaces the old one in the same update), records `renewed`, and commits. One upstream call per burst follows from the lock, across workers.
- `invalid_grant`, other 4xx, or an exhausted retry ends the session (`renewal_failed`), writes `authentication_event` `renewal_failed` with the session reference in the payload, and every waiter gets `401 session_expired`. A waiter that acquires the lock after the session ended re-reads its end reason and applies the D5 step 3 mapping, so it also gets `session_expired`; a lock timeout returns `503` and is never mapped to `unauthenticated`.
- Renewal never extends the absolute deadline, and no renewal is attempted at or after it. Renewal does not count as user activity.
- Logout takes the same lock, so logout and renewal serialize: a renewal that finds the session ended stops; a logout after a renewal revokes the rotated token.

### D7. Logout, revocation and end-session

- `POST /auth/logout` (D5 checks). For a session that is already ended, the origin checks still apply; `X-CSRF-Token` is validated against the retained digest when present and is not required, because a page reloaded after the session ended cannot read the token and the request can only clear the cookie and record the outcome. Revocation is then `not_attempted`, and the IdP end-session below still starts, because the authentik session may outlive the Nebula one. Under the row lock: end the session (`logout`), revoke the current refresh token at the revocation endpoint (RFC 7009, `token_type_hint=refresh_token`, client authentication, 5 s timeout, no retry), set the token ciphertext to NULL, record `logout` with the outcome, and clear the cookie.
- Response `logout-result-v1`: `revocation` = `succeeded` | `failed` (with a non-secret reason) | `not_attempted` (no live tokens). `end_session` = `pending` with the end-session URL, or `failed` (`no_endpoint`) when discovery has no end-session endpoint. Revocation failure is never reported as success.
- **End-session lifecycle (F0021-S0005 AC7).** Outcomes: `pending` → `completed` | `failed` | `unconfirmed`, each set once.
  - At logout the BFF generates a 256-bit end-session token, stores its digest (column `end_session_state_digest`), the request time and `pending` on the session row, sets the cookie `__Host-nebula_logout` (value = the token; `Secure`, `HttpOnly`, `SameSite=Lax`, `Path=/`, no `Domain`, `Max-Age` 180 s) in the logout response, and records `logout` with `end_session.status = pending` (or `failed`/`no_endpoint`, with no cookie). `Lax` lets the cookie travel on the IdP's top-level redirect back to the BFF.
  - The end-session URL carries `client_id` only: **no `id_token_hint`** (no token in a URL), no `state` and no `post_logout_redirect_uri`. authentik 2026.2.0 implements neither (feature G1 probe, Firefox: `artifacts/runtime/r3-end-session-probe.txt`; the provider's post-logout field was removed in 2020 and `end_session.py` has no handling), and its `default-invalidation-flow` ends the IdP session but then lands on authentik's own login page. The return is therefore configured at the IdP: a custom invalidation flow `nebula-brain-invalidation` of `UserLogoutStage` followed by a static `RedirectStage` to `{BRAIN_PUBLIC_ORIGIN}/api/auth/end-session/return`, assigned to the `brain` provider. The deployment sets that origin (dev blueprint: `http://localhost:5173`; the e2e stack: `http://localhost:4173`; production: F0026).
  - `GET /auth/end-session/return` (no session or CSRF needed; the session is already ended) reads `__Host-nebula_logout`: one conditional `UPDATE … WHERE end_session_state_digest = digest(cookie) AND end_session_outcome = 'pending' RETURNING`. Within 2 minutes of the request time → `completed`; later → `unconfirmed`. It appends the matching `session_event` (`end_session_completed` or `end_session_unconfirmed`), clears the cookie and redirects to `/signed-out?end_session=<outcome>`. A missing, unknown or used cookie redirects to `/signed-out` with no outcome and records nothing. `failed` is recorded only at logout, for `no_endpoint`; the IdP cannot send an error to this route, so there is no `error` parameter. **Residual risk, accepted:** the return is a browser navigation, so `completed` means the browser came back to the route with a valid, unexpired logout cookie. A forged navigation within the 2 minutes could record `completed` before the IdP ended its session; the signed-out page's `prompt=login` makes the next sign-in ask for credentials regardless.
  - A browser that never returns (authentik error page, closed tab, a blocked redirect): every `GET /auth/login`, `POST /auth/logout` and `GET /session` first sweeps up to 100 sessions with `pending` older than 2 minutes (`FOR UPDATE SKIP LOCKED`) to `unconfirmed`, with their events. The durable record therefore appears on the next BFF request after the deadline.
  - The shell keeps `{revocation, end_session: "pending", started_at}` in `sessionStorage` under `nebula.signout` (outcome only, no token), then navigates top-level to the URL. The signed-out page shows "signed out at the identity provider" only for `?end_session=completed`; for `failed`, `unconfirmed`, or any load of a shell page that finds a `pending` record older than 2 minutes, it shows the "could not confirm sign-out at the identity provider" warning. It then deletes the record.
- The signed-out page's "Sign in" link uses `/api/auth/login?prompt=login`, so the IdP asks for credentials even if its session survived.

### D8. Re-authentication and cross-tab signals

- The shell opens `/api/auth/login?mode=popup&reauth=<ref>&return_to=<route>` in a named popup. `ref` is 128 random bits held in page memory.
- On success the callback creates a new session (the old one ends `replaced`, or `principal_changed` for a different principal) and returns a minimal HTML page (`Content-Security-Policy: default-src 'none'; script-src 'nonce-…'`). The page posts `{type: "nebula.reauth", ref}` on `BroadcastChannel("nebula-session")` and to `window.opener` with the exact public origin, then closes. BroadcastChannel is same-origin only and survives an opener cut by the IdP's opener policy. On failure no message is sent.
- The shell accepts the signal only from its own origin with the pending `ref`, then reads `GET /session`. Same principal: GETs retry once, and blocked mutations go to re-confirmation. Different principal: discard everything, run hygiene, go to Home. If the popup is blocked or closed (checked every 500 ms), the dialog offers the redirect fallback.
- Cross-tab: `signed-out` and `principal-changed` messages on the same channel, plus a background `GET /session` every 30 seconds while the page is visible and on focus. This keeps the 60-second bound (A8) and detects grant-revision changes.

### D9. Rejected-credential throttle in PostgreSQL

- Fixed windows aligned to the clock: `BRAIN_THROTTLE_LIMIT` (default 20) and `BRAIN_THROTTLE_WINDOW_SECONDS` (default 60; startup refuses a value that does not divide 3600). `window_start = to_timestamp(floor(epoch / w) * w)`. The client key is the immediate peer address, or the rightmost untrusted `X-Forwarded-For` entry when the peer is in `BRAIN_TRUSTED_PROXIES` (dev: `127.0.0.1/32` for the Vite proxy).
- Each rejected credential (bearer rejection, unknown or ended session cookie, callback failure) first **reads** the window row (`SELECT rejected_count … WHERE client_key = $1 AND window_start = $2`, no lock).
  - Read count > limit (the window's `rate_limited` event is already written): `429 rate_limited` with `Retry-After` (seconds to window end). **No write of any kind.** This is the steady throttled path (S0008 NFR).
  - Otherwise (no row or count ≤ limit): `INSERT … ON CONFLICT (client_key, window_start) DO UPDATE SET rejected_count = rejected_count + 1 RETURNING rejected_count`, atomic across workers. Returned ≤ limit: today's response and event. Returned = limit + 1: one `rate_limited` event, then `429`. Returned > limit + 1 (concurrent workers that read before the threshold was crossed): `429`, no event.
  - Bound: limit + 1 `authentication_event` rows per client per window. Counter writes past the threshold are bounded by the number of requests in flight across workers at the moment it is crossed; after that the path is read-only.
- Every refusal that rests on a presented credential counts: bearer rejections, unknown, expired or ended session cookies, callback failures, `csrf_rejected` and `ambiguous_credentials` (a flood of any of them would otherwise be an unbounded write path). A callback from a throttled client is redirected to `/too-many-attempts` (the popup failure page in popup mode).
- While throttled, verification still runs locally (cached JWKS, session lookup), so a valid credential is served (S0008 AC4). A throttled rejection makes no upstream IdP call and no JWKS refetch: a bearer token whose signing key is not cached is checked against the throttle first (one read) and refused without the fetch. Windows older than `max(10 minutes, 10 windows)` are deleted when an upsert returns 1 (once per new client window). Losing counters on restart only resets the allowance.

### D10. Session endpoint, active knowledge base and flags

- `GET /session` returns `browser-session-v1`: principal (ID, display name, kind, issuer), session deadlines and server time, CSRF token, current memberships with tenant and knowledge-base display names and role, `grant_revision`, active knowledge base, and flags. `grant_revision` is an opaque digest of the sorted current memberships (ID, grant revision); any grant, revocation or revision change changes it. It returns no token.
- `PUT /session/active-knowledge-base` (`active-knowledge-base-update-v1`) checks the requested pair against current memberships in the same request. Otherwise `422 knowledge_base_not_available` and the value is unchanged. A change records `session_event` `active_knowledge_base_changed`; it is a session preference, not an authorization event. Engine authorization never reads it.
- Flags come from committed `config/experience-flags.yaml`, re-read when its modification time changes, so changing a flag needs no rebuild or restart. Unknown keys are off in the shell.
- Display name: ID-token `name`, then `preferred_username`, otherwise null (the shell shows the localized "Signed-in user"). The subject is never shown.

### D11. Return routes

The server accepts `return_to` only when it is a relative path matching an allowlist in `config/experience-routes.yaml` (anchored patterns for `/` and `/reviews/{uuid}`), after percent-decoding and rejecting `\`, `//`, control characters and schemes. Anything else becomes `/`. A shell unit test keeps the allowlist and the client route registry in step.

### D12. Shell stack and route seam (BLUEPRINT section 2.1 confirmed)

- React 18.3 and TypeScript 5.7 (the existing `experience/` app), Vite 6, React Router 7 data router with route-level `lazy`, TanStack Query 5 for server state, Zustand 5 for session and UI state (in memory only; no `persist` middleware), Tailwind CSS 4 with shadcn/ui (Radix) components, react-i18next with en-US resources, Vitest 5 with Testing Library, Playwright with `@axe-core/playwright` for end-to-end, real-browser and accessibility proof.
- One `apiClient` wrapper is the only `fetch` caller. It uses `credentials: "same-origin"`, adds `X-CSRF-Token` on unsafe methods, registers each request with the hygiene abort registry, maps the D5 outcomes, never sets `Authorization`, and never retries an unsafe method. ESLint rules forbid `localStorage`, `indexedDB`, `caches`, and `sessionStorage` outside the sign-out outcome key.
- Hygiene triggers (logout, principal change, active knowledge-base change, `grant_revision` change) abort every registered request, call `queryClient.clear()`, reset resource stores, and only then render the new state.
- Route registry: one module lists `{path, flag, lazy}` entries. Routes: `/` Home, `/reviews/:reviewItemId` (flag `review-panel`), `/signed-out`, `/sign-in-failed`, `/sign-in-unavailable`, `/too-many-attempts`, and not-found; a failed lazy import renders `RouteLoadError` inside the frame (PRD status/error layouts). Each lazy route builds to its own chunk; `pdfjs-dist` and `fflate` stay out of the entry chunk.
- Entry-chunk budget: **180 kB gzip** of initial JavaScript, checked in CI by `experience/scripts/check-bundle-budget.mjs` against the Vite manifest.

## Consequences

- One deployable; the cookie path shares verification and audit with the bearer path, so S0002 AC6 regression is a direct test.
- PostgreSQL holds sessions and counters; no new infrastructure. Each cookie request makes one indexed session read, and idle writes happen at most every 30 seconds.
- A renewal holds a row lock for up to about 11 seconds in the worst case; only requests of the same session wait.
- Dev tooling that obtains ROPC tokens must send the client secret.
- `tenant` and `knowledge_base` gain nullable display names; dev seed data sets them.
- F0022, F0023 and F0067 add routes through the registry and inherit D12 without touching session code.
- ADR-0051 and this record were accepted on 2026-11-29 after S0009 passed.

## Alternatives Considered

- **Separate BFF service:** an extra hop that carries tokens or a shared secret to the engine and duplicates verification. Rejected.
- **New confidential provider `brain-web`:** authentik issues per-provider issuers, so the same person would resolve to a second principal without grants. Rejected in favour of making `brain` confidential.
- **Redis or in-process session and counter stores:** no Redis in the stack, and in-process state breaks single renewal and the throttle bound across workers. Rejected.
- **Signed (stateless) session cookie:** cannot be revoked server-side and would carry state in the browser. Rejected by ADR-0051 D1.
- **`SameSite=Strict`:** breaks the IdP callback and the first post-login navigation. Rejected; CSRF is enforced by D5.
- **`id_token_hint` on end-session:** puts a token in a URL. Rejected; `client_id` is used.
- **Reporting end-session as done once the URL is issued:** cannot observe an IdP failure (plan review ARCH-03). Rejected for the BFF return route with a 2-minute `unconfirmed` bound.
- **Binding the return with `state` and `post_logout_redirect_uri`:** the original D7 design. Rejected at feature G1 because authentik 2026.2.0 implements neither (see above); a cookie binds the return instead.
- **Deriving the CSRF token as an HMAC of the session ID:** no storage, but every key rotation would change the token under open tabs. Rejected for the encrypted secret (plan review ARCH-01).
- **Throttle counter incremented on every rejection:** writes on every throttled request (plan review BUILD-02). Rejected for read-then-upsert.
- **CSRF double-submit cookie:** needs a script-readable cookie. Rejected in favour of a synchronizer token in the session body.

## Acceptance (separate from Phase B approval)

Accepted 2026-11-29, after F0021-S0009 passed in Chromium and Firefox against authentik, PostgreSQL, the engine and the built shell: no token in browser-visible state, one refresh grant per burst, rotated-token revocation, forced revocation failure reported, end-session `completed`/`failed`/`unconfirmed` outcomes recorded, principal-change isolation, malicious return routes, and mutation continuity with re-confirmation (master blueprint section 121.2 items 8 and 9). ADR-0051 was accepted in the same step.

## References

- [ADR-0051](ADR-0051-browser-session-and-revocation-contract.md), [ADR-0049](ADR-0049-shared-identity-and-verified-principal-boundary.md), [ADR-0072](ADR-0072-observatory-is-a-read-only-projection.md)
- `planning-mds/architecture/master-blueprint.md` sections 119.3, 119.5, 120.5, 121.2
- RFC 7636 (PKCE), RFC 7009 (revocation), OpenID Connect RP-Initiated Logout 1.0, RFC 6265bis (cookie prefixes, SameSite)
