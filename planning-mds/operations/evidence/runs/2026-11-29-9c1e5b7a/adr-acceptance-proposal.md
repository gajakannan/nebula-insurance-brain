# F0021 ADR acceptance proposal — ADR-0051 and ADR-0082

- Prepared: 2026-11-29, by Claude (Sonnet 5.5) / Architect
- Basis: approved feature run `2026-11-28-47f4da29` (merged as #72, `acde3cf`; CI green on all 8 checks).
- Decision run: `2026-11-29-9c1e5b7a`

ADR acceptance is a separate decision from approving and merging the feature. Merging this PR records the operator's acceptance.

## Proposed disposition

- **Accept ADR-0051** (browser session and revocation contract). Its formal acceptance condition, master blueprint section 121.2 items 8 (session transport) and 9 (mutation continuity) passing against the real issuance, storage, renewal and logout flow including an upstream revocation failure, is met by F0021-S0009.
- **Accept ADR-0082** (BFF session runtime and shell foundation), which refines ADR-0051 without changing D1–D6 and is accepted in the same step as its own Acceptance section requires.

## Proof map

All browser proofs run in Chromium and Firefox against authentik 2026.2.0, PostgreSQL, the engine and the built shell (`experience/e2e/`, 28/28 from clean volumes via `scripts/e2e/run.sh`). Engine: 2123 passed; the 3 `pg_dump` restore tests fail as at baseline (environment).

| Required proof | Where it is proven |
|---|---|
| No token in browser-visible state; cookie attributes | `e2e/transport.spec.ts` |
| One refresh grant per burst; the rotated token is the one revoked | `e2e/refresh.spec.ts`; `engine/tests/security/test_bff_renewal.py` |
| Forced revocation failure is reported, recorded and shown | `e2e/refresh.spec.ts`; `test_bff_logout_session.py` |
| End-session `completed` / `failed` / `unconfirmed` recorded | `e2e` logout spec; `test_bff_logout_session.py`; `logout-result-v1` conformance cases |
| Principal-change isolation; malicious return routes | `e2e` specs; `test_bff_cookie_path.py` |
| Mutation continuity with re-confirmation (no automatic replay) | `e2e` re-auth spec; `shell/__tests__` blocked-queue tests |

**CI:** PR #72 passed contracts, runtime-suites, runtime-stack, experience, product-gates, framework-validators and reproducibility. Scans: gitleaks clean, pip-audit and pnpm audit 0, ZAP 0 fail / 0 warn.

**Independent review:** G3 code review and security review in `runs/2026-11-28-47f4da29/`; findings fixed or carried as CR/SEC-F0021-L1..L5 in `pm-closeout.md`.

## Residuals that do not block acceptance

- **Production end-session flow:** the custom `nebula-brain-invalidation` authentik flow exists in the dev and e2e blueprints only. F0026 delivers the production version; until then production logout reports `unconfirmed` or `failed` with the warning (operator confirmed 2026-11-29, together with the 2-minute return window).
- **Deferred lows:** CR/SEC-F0021-L1..L5 in `pm-closeout.md`.
- The production ingress, secret store and trusted-proxy list are F0026.

## Operator decision

Accept ADR-0051 and ADR-0082, recorded by merging this PR.
