# Feature Evidence README — F####-{slug} run {run-id}

> Template for `{NEBULA_PRODUCT_ROOT}/planning-mds/operations/evidence/runs/{run-id}/README.md`
> per §8 of the Feature Evidence Package Standardization contract.

## Run Summary

One paragraph describing what changed, who ran the action, and the lifecycle action (`feature` / `build` / `validate`).

## Status

Final state for this run: `draft` / `in-progress` / `approved` / `superseded` — must agree with `evidence-manifest.json` `status`.

## Evidence Index

- `evidence-manifest.json` — schema v1 (§11)
- `action-context.md` — Run Identity, Inputs, Assumptions, Scope Boundaries, Lifecycle Stage
- `artifact-trace.md` — read/written artifacts + Run Environment when needed
- `gate-decisions.md` — pass/fail/skip per gate row (§17 stage matrix)
- `commands.log` — JSON Lines per §13
- `lifecycle-gates.log` — lifecycle gate run summary
- Role and gate reports — list `g0-…`, `g1-…`, `g2-…`, `test-plan.md`, etc.

## Validation Summary

Each validator invocation (tracker, story-index, KG, template, feature-evidence) with exit code and rule IDs encountered. Mirror the `lifecycle-gates.log` contents and the manifest `gate_results`.

## Open Follow-ups

Deferred recommendations, validator defects, and operational follow-ups. Each item should reference an external ticket or `Recommendation Acceptances` line in `pm-closeout.md`.

## Run status (2026-11-28)

- G0 PASS (`g0-assembly-plan-validation.md`; run-gate journal complete).
- **G1 BLOCKED — runtime preflight cannot be restored.** The WSL distro has no `docker`; the Windows `docker.exe` (29.6.2) cannot reach the Docker Desktop engine (`dockerDesktopLinuxEngine` pipe absent, so the daemon is not running). No local PostgreSQL or authentik exists. Needed for: PG 18 two-worker renewal test, authentik confidential-client checks (R3), Firefox `Secure` cookie check, and the S0009 Chromium+Firefox proof.
- To resume: start Docker Desktop with WSL integration for this distro, then `resume-brief.py --product-root <root> --run-id 2026-11-28-47f4da29`. Branch `feature/F0021-native-react-shell` (from main a93da86); no code written yet.

## Resumed 2026-11-28 (Docker Desktop running)

- G1 PASS (`g1-runtime-preflight.md`): PG 18 `brain_f0021` at head, authentik 2026.2.0 healthy, baseline engine 1878 pass / 3 pre-existing pg_dump failures, experience 12 pass. Firefox 132 + Chromium 151 accept `__Host-` Secure cookies on http://localhost (confirmed).
- R3 partly verified: authentik provider has no `post_logout_redirect_uris` field (use `redirect_uris`/`logout_uri`); blueprint invalidation slug is `default-provider-invalidation-flow`. Return-with-state behavior still to be tested once the confidential client exists (Step 2, before Step 6).
- Build Step 1 started: `engine/migrations/versions/0018_f0021_browser_sessions.py` written; upgrade / refused-empty-downgrade / re-upgrade verified on `brain_f0021`. **Not yet done in Step 1:** settings + key ring, ORM models, `BrowserSessionStore`, `CredentialThrottle`, reason codes, migration tests.
- Manifest status `in-progress`; changed_paths/diff artifact not yet refreshed for code paths (do at G2).

## Build Step 1 checkpoint (2026-11-28)

Done: migration 0018 + tests; `brain_security.bff.token_crypto` (key ring, AES-256-GCM; 17 tests); `Settings` BFF fields and validators (20 tests); 12 new `AuthenticationReason` values; ORM models; `BrowserSessionStore` (15 PostgreSQL tests: single-use attempts, replace/principal_changed, idle/absolute enforcement, touch, idempotent end, end-session rules, sweep, renewal row lock, waiter sees ended session); `CredentialThrottle` (6 tests: read-first, one crossing, no writes while throttled). ruff and mypy clean.
Full engine suite after Step 1: only the 3 known `pg_dump` failures remain (`artifacts/test-results/g2-step1-engine.txt` is the pre-fix run, 5 failed; the 2 ontology tests that assumed head = 0017 were adapted and re-run green).
Design decision: `display_name` is NOT mapped on `TenantRow`/`KnowledgeBaseRow` (it broke ORM seeding at older revisions); read it via `TENANT_NAMES`/`KNOWLEDGE_BASE_NAMES` Core tables.
Open in Step 1: dev seed display names; `authentication_event` payload (session ref, CSRF cause, client key) needs the AuthenticationEvent contract/schema widened (architect, shared semantics: run blast.py first) — do at Step 3/4 when first needed.

## Build Step 2 (2026-11-28): authentik confidential client — done, with an R3 finding that needs a decision

Done: dev blueprint `brain` provider is `confidential` (dev-only secret `brain-dev-client-secret`), redirect URIs for `http://localhost:{5173,4173}/api/auth/{callback,end-session/return}` (stale :8100 removed), invalidation flow `default-invalidation-flow`; `scripts/dev/seed_principals.py` sends the secret; all 3 seeded principals still authenticate; blueprint applied via `ak apply_blueprint`.

**R3 result (evidence: `artifacts/runtime/r3-end-session-probe.{mjs,txt}`, Firefox against authentik 2026.2.0):**
- `default-provider-invalidation-flow` (what the blueprint used) has NO stages: it shows a page and does not end the IdP session (next sign-in did not ask for credentials). `default-invalidation-flow` (plan D2) has `UserLogoutStage` and does end it (next sign-in asks for credentials). Blueprint switched.
- authentik 2026.2.0 does NOT implement `post_logout_redirect_uri`/`state` (the provider field was removed in migration 0004; no handling in `end_session.py`). After end-session it lands on authentik's login page; the BFF return route is never called. ADR-0082 D7 as written can only ever record `unconfirmed`, so S0005 AC7 `completed` is unreachable.
- A `RedirectStage` (static) exists, so a custom invalidation flow `[UserLogoutStage, RedirectStage → BFF return URL]` is feasible, but it cannot echo `state`; binding would need a short-lived BFF cookie instead (changes ADR-0082 D7 → Architect/operator decision).
- Also observed: authentik accepts the ROPC password grant without `client_secret` for the confidential client (dev flow only; does not affect the BFF code exchange).

## Option A applied (2026-11-28, operator decision)

End-session return is now bound by a `__Host-nebula_logout` cookie (SameSite=Lax, 180 s), not `state`. Changed: ADR-0082 D2/D7 (+ rejected alternative), assembly plan (R3 resolved, Steps 6/8, risks), S0005 AC7 wording (`failed` = no endpoint only), acceptance checklist, GETTING-STARTED, `bff-api-design.yaml` (return route reads the cookie; logout sets it), `logout-result-v1` description, data-model, kg-source entity note, dev blueprint (custom flow `nebula-brain-invalidation` = UserLogoutStage + static RedirectStage → http://localhost:5173/api/auth/end-session/return; end-session redirect URIs removed). Decision logged in `.kg-state/workstate/F0021-2026-11-28-47f4da29.yaml` (topic plan-story-reconcile). Tracker validator PASS; contract bundle `--check` PASS; KG compiled (coverage-report refresh deferred to G8 per contract).
Probes (Firefox + Chromium vs authentik 2026.2.0, `artifacts/runtime/r3-*`): flow ends the IdP session, returns to the BFF route, next sign-in asks for credentials, and the Lax logout cookie is sent on the return. Caveat: localhost origins are same-site, so cross-site is covered by the Lax top-level-GET rule, not by this probe. The e2e stack on 4173 needs its own blueprint copy with the 4173 redirect target. Residual risk (forged return within 2 min can record `completed`) accepted in ADR-0082 D7.

## Build Step 3 (2026-11-28): sign-in and callback — done (S0001)

Built: `brain_security.bff` (`oidc_client`, `id_token`, `pkce`, `return_routes`, `cookies`, `client_key`), `brain_api` (`bff.py` composition, `bff_pages.py`, `routes/auth.py`, `create_app(enable_bff=…)`, `BadRequestError`/`IdpUnavailableError`, `get_bff`, `reject_credential`), `config/experience-routes.yaml` + `config/experience-flags.yaml`, `httpx2` as a brain-security runtime dependency (uv.lock updated).
Tests: 32 cookie/key/return-route/PKCE, 21 OIDC client + ID token, 29 S0001 API tests on PostgreSQL (login params, single-use callback, 10 failure reasons each = one event / no session / no reason on page, return-route allowlist, replaced vs principal_changed, popup success/failure pages). Full engine suite: only the 3 known pg_dump failures (`artifacts/test-results/g2-step3-engine.txt`). ruff + mypy clean.
Real authentik smoke (Firefox login + in-container BFF; `artifacts/runtime/step3-real-authentik-*`): PKCE + confidential code exchange + real ID token/nonce + principal provisioned + session stored, no auth events. **Finding fixed:** authentik derives the issuer (discovery `issuer`, token `iss`) from the request Host, so every back-channel call now sends the public issuer's Host; JWKS also goes via the back-channel.
Not yet done in Step 3: the throttle wrapping of callback failures (Step 4); `bff-api-design.yaml` is still not merged into `brain-api.yaml` (do once all BFF routes exist). AC7 wording change is still awaiting explicit operator approval (see earlier question).

## Build Step 4 — cookie request path, CSRF, ambiguity, throttle (S0002, S0008) — 2026-11-28

Built and tested; evidence `artifacts/test-results/g2-step4-engine.txt` (2086 passed, 5 skipped, the same 3 known `pg_dump` failures), ruff and mypy clean.

- **Contract widening (shared semantics).** `AuthenticationEvent` gained optional `session_id`, `cause` (`cross_site`, `origin_mismatch`, `origin_missing`, `token_missing`, `token_mismatch`) and `client_key`; the `authx-kernel.schema.json` reason enum now lists all 21 reasons. `blast.py` found no KG bindings for the schema or `authx.py`; the consumers are `brain_persistence.authx`, `brain_security.audit`, the sink and `tests/contract/test_authx_kernel.py` (new test validates every reason and the optional members, and refuses an unknown cause or member). The change is additive (existing events validate unchanged). Architect review of this widening is part of the G7 reconciliation.
- **D5 pipeline in `current_principal`**: ambiguity (400) → bearer path unchanged → cookie lookup mapped by stored end reason → CSRF/origin/`Sec-Fetch-Site` for unsafe methods → verify and resolve → principal mismatch/disabled ends the session → idle touch unless `X-Nebula-Activity: background`. Renewal (D5 step 5) is Step 5.
- **Throttle (D9)** now wraps every rejection through one `Rejector`; counted: bearer, session cookie, callback, `csrf_rejected`, `ambiguous_credentials` (decision recorded in ADR-0082 D9). A bearer token whose key is not cached is refused without a JWKS fetch once the client is over the limit (`OidcJwksVerifier.knows_signing_key`).
- `Cache-Control: no-store` and `Vary: Cookie` on every response to a session-cookie request (middleware, covers 401/403/429); no CORS headers.
- Tests: `tests/security/test_bff_cookie_path.py` (60). One existing assertion (`test_authx_principals`) was widened to allow the rejection-counter statements; its protected-table check is unchanged.
- Limitation: the engine has only POST mutations, so PUT/PATCH/DELETE coverage uses a test-only route; the real `/reviews/batches/{id}/decisions` route is covered for POST.

## Build Steps 5 and 6 — renewal/lifetime, logout, end-session, session endpoint (S0003, S0005 server, S0006 server) — 2026-11-28

Evidence: `artifacts/test-results/g2-step6-engine.txt` (2123 passed, 5 skipped, the same 3 known `pg_dump` failures; ruff, ruff format and mypy clean).

- **Renewal (`brain_api/renewal.py`)**: 60 s margin; row lock with re-read of the expiry (one upstream grant per burst, 12 concurrent requests → 1 call); one retry after 500 ms for network, timeout and 5xx only; `invalid_grant`, other 4xx, a token that fails verification or an exhausted retry end the session `renewal_failed` (event with session reference; every later request gets `session_expired`); a waiter that finds the session ended maps by end reason; lock timeout → 503 and the session stays live. Rotated refresh token replaces the old one in the same update; CSRF secret unchanged; absolute deadline never extended. Tests `test_bff_renewal.py` (13).
- **Logout**: `POST /auth/logout` under the same row lock; RFC 7009 on the token held after rotation (5 s, no retry); failures reported as `failed` with reason (`idp_unreachable`/`idp_timeout`/`idp_rejected`) and recorded in the `logout` session event; session ends in every case, tokens discarded, cookie cleared; a live session needs CSRF, an ended one needs only the origin checks (a present token is still verified); double submit → `session_already_ended`, one revocation, one binding cookie.
- **End-session (Option A)**: URL carries `client_id` only; `__Host-nebula_logout` cookie binds the return; `GET /auth/end-session/return` records `completed` (within 2 min) or `unconfirmed` once; unknown/used/missing cookie records nothing; stale `pending` rows are swept on login, logout and `GET /session`; no endpoint → `failed/no_endpoint`.
- **Session endpoint**: `GET /session` (schema-valid `browser-session-v1`, no token, same CSRF token on every read, current memberships with display names, `grant_revision` digest, flags re-read on file change) and `PUT /session/active-knowledge-base` (CSRF-protected, 422 `knowledge_base_not_available` for a non-membership, no event when unchanged; a revoked active KB resets to none and records the change). Tests `test_bff_logout_session.py` (25).
- **Defect found by the tests**: writing a session event on a second connection while holding the row lock blocks forever (the event's FK waits for the lock). Events inside the lock now go through `LockedSession.record_event`.
- Not yet done: merge of `bff-api-design.yaml` into `brain-api.yaml` and snapshot regeneration (G2, with the other contract work); seed display names for the dev stack.

## Build Steps 7 and 8, G2 and G3 — 2026-11-28

- **Step 7 (shell):** `experience/src/shell` (one `apiClient`, session store, hygiene, popup re-authentication with a held-request queue, idle warning, route registry with flags, pages), Review Panel under `src/features/review-panel`; 60 tests; 167 kB gzip initial JavaScript.
- **Step 8 (proof):** `docker-compose.e2e.yml`, `docker/e2e/` (engine image, idp-recorder), `scripts/e2e/` (run, seed), `experience/e2e/` (six spec files). **28 of 28 pass in Chromium and Firefox from clean volumes** (`artifacts/e2e/`).
- **Contracts:** three resources adopted into the F0011 bundle; OpenAPI 0.7.0.
- **G2:** `g2-self-review.md`, `test-plan.md`, `test-execution-report.md`, `coverage-report.md`, `deployability-check.md`; four scan classes in `artifacts/security/`; `validate-feature-evidence.py --stage G2` passes.
- **G3:** `code-review-report.md` (APPROVED WITH RECOMMENDATIONS), `security-review-report.md` (PASS, one Medium fixed in the run), `architect-implementation-review.md` (PASS); `--stage G3` passes.
- **Stopped at G4:** approval is the operator's decision. Open for the operator: the S0005 AC7 wording change, whether and how to commit, and the Playwright upgrade (1.49.1 → 1.65.1, done to clear a high advisory).

## Closeout — G4 to G8, 2026-11-28

G4 approved by the operator ("approve and continue through G8"); G5 signoff ledger (45 rows) and STATUS provenance; G6 candidate and tracker validation; G7 KG reconciliation (`bindings/f0021.yaml`, new migration node); G8 archive move to `planning-mds/features/archive/`, trackers regenerated, prior manifests patched, `latest-run.json` written, manifest `approved`. Nothing is committed: the working tree (staged and unstaged) is on branch `feature/F0021-native-react-shell`.
