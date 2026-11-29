# Code Review Report — F0021 native React shell and OIDC session, run 2026-11-28-47f4da29

- Reviewer: Claude (Sonnet 5.5) / Code Reviewer
- Date: 2026-11-28
- Assessment: APPROVED WITH RECOMMENDATIONS

## Scope

Backend: `brain_security.bff`, `brain_persistence.browser_sessions`/`credential_throttle`/`browser_session_models`, migration 0018, `brain_api` (`deps`, `bff`, `renewal`, `experience`, routes `auth` and `session`, errors, middleware), contract adoption. Frontend: `experience/src/shell`, `src/features/review-panel`, `src/ui`, i18n, build and test configuration. Harness: `docker-compose.e2e.yml`, `docker/e2e`, `scripts/e2e`, Playwright specs.

## Assessment

- **Layering and patterns:** the cookie path reuses the existing verifier and principal resolver (one verification code path for bearer and cookie); the BFF is composed in `build_bff` and absent when unconfigured; route handlers and authorization are unchanged. ProblemDetails for every refusal; stable codes with no internal reason.
- **Concurrency:** one conditional `UPDATE … RETURNING` makes login attempts and end-session returns single use across workers; renewal and logout share one row lock; throttle uses an atomic upsert and is read-only above the limit.
- **Frontend:** one `apiClient` is the only `fetch`; state is in memory; hygiene is awaited before a new state renders; lint rules enforce the no-storage and no-`Authorization` rules; dialogs and the idle warning load lazily to keep the entry chunk at 167 kB gzip.
- **Tests:** every AC has a test; negative tests assert that no handler ran and no row was written; the e2e specs assert on the database and on identity-provider observations rather than on UI text alone.
- **Changed-line coverage:** engine 94.5%, shell 90% lines (≥ 80%).

## Findings

None critical or high.

- **Medium (fixed):** a lock-held write on a second connection deadlocks; events inside the lock now use `LockedSession.record_event` (found by a test).
- **Medium (fixed):** engine access-token verification used the public IdP URL; it now uses the back-channel base URL (found by the e2e stack).
- **Low (recommendations):**
  - **CR-F0021-L1** (low, non-blocking, deferred; owner Backend, F0026 retention work): `browser_sessions.py` is long (about 800 lines); split attempts, sessions and end-session into modules when F0026 adds retention.
  - **CR-F0021-L2** (low, non-blocking, deferred; owner Backend, next change to `deps.py`): `deps.py` now holds the throttle, CSRF and cookie pipeline; extracting a `session_auth` module would keep it readable.
  - **CR-F0021-L3** (low, non-blocking, deferred; owner DevOps, next dev-stack change): `scripts/dev/seed_principals.py` seeds identities only; dev seed data for tenant and knowledge-base display names exists in `scripts/e2e/seed.py` but not for the regular dev stack (R4 says dev seed sets names).
  - **CR-F0021-L4** (low, non-blocking, deferred; owner Frontend, next dialog added): The shell's `Dialog` is a thin Radix wrapper; if more dialogs arrive, add the shared `ui/` primitives from shadcn properly rather than extending it.
  - **CR-F0021-L5** (low, non-blocking, deferred; owner DevOps, documented in the compose header): `docker-compose.e2e.yml` and the dev stack publish the same ports; running both needs the dev stack stopped (documented in the compose header).

## Recommendation

APPROVE WITH RECOMMENDATIONS.

## Recommendations

- [low] CR-F0021-L1 split `browser_sessions.py` into attempts, sessions and end-session modules — owner: Backend; follow-up: F0026 retention work
- [low] CR-F0021-L2 extract a `session_auth` module from `deps.py` — owner: Backend; follow-up: the next change to `deps.py`
- [low] CR-F0021-L3 seed tenant and knowledge-base display names in the regular dev stack — owner: DevOps; follow-up: the next dev-stack change
- [low] CR-F0021-L4 add the shared shadcn `ui/` primitives when more dialogs arrive — owner: Frontend; follow-up: the next feature that adds a dialog
- [low] CR-F0021-L5 document that the e2e and dev stacks publish the same ports — owner: DevOps; follow-up: already in the compose header; mention it in the e2e README
