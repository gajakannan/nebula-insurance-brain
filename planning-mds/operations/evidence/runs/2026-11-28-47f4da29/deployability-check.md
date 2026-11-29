# F0021 Deployability Check

- Role: DevOps
- Reviewer: Claude (Sonnet 5.5) / DevOps
- Date: 2026-11-28
- Run: `2026-11-28-47f4da29`
- Verdict: PASS

Result: PASS

## What was checked

| Check | Command / evidence | Result |
|---|---|---|
| Clean-volume stack build and start | `scripts/e2e/run.sh` (compose project `brain-e2e`: `docker compose -f docker-compose.e2e.yml up -d --build` from clean volumes) | PostgreSQL, authentik with the e2e blueprint, idp-recorder and the engine image build and start; authentik applies the blueprint on first boot; the engine runs `alembic upgrade head` (0018) before serving |
| Engine readiness | `GET /openapi.json` on the engine container | 200, served from the installed contract bundle (0.7.0) |
| Seed and browser proof | `scripts/e2e/seed.py`, Playwright in Chromium and Firefox | 28 of 28 specs pass |
| Built shell | `pnpm build` and `vite preview` on 4173 with `/api` proxied to the engine | Serves; `check-bundle-budget.mjs`: 167 kB gzip initial JavaScript (budget 180 kB) |
| Existing services | `docker-compose.yml` unchanged; the e2e stack is a separate project | No effect on the dev stack (it publishes the same ports, so the two are not run together; stated in the compose header) |
| Migration | `0018_f0021_browser_sessions` up and down on PostgreSQL (`test_browser_session_migration.py`) | Expand-only; downgrade refuses when session rows exist |

## Environment-variable contract (new, all optional)

| Variable | Meaning | Default |
|---|---|---|
| `BRAIN_PUBLIC_ORIGIN` | exact scheme://host[:port] of the shell | `http://localhost:5173` |
| `BRAIN_PUBLIC_API_PREFIX` | public mount of the engine | `/api` |
| `BRAIN_OIDC_CLIENT_SECRET` | confidential client secret; the BFF is mounted only with this and the key ring | unset (BFF off, bearer path unchanged) |
| `BRAIN_OIDC_BACKCHANNEL_URL` | base URL for server-to-IdP calls (discovery, token, revoke, signing keys) | issuer origin |
| `BRAIN_SESSION_KEYS` | `kid:base64(32 bytes)` key ring for token encryption | unset |
| `BRAIN_TRUSTED_PROXIES` | CIDRs whose `X-Forwarded-For` is believed | none |
| `BRAIN_THROTTLE_LIMIT`, `BRAIN_THROTTLE_WINDOW_SECONDS` | rejected-credential throttle (window divides 3600) | 20, 60 |
| `BRAIN_EXPERIENCE_FLAGS_PATH`, `BRAIN_EXPERIENCE_ROUTES_PATH` | flag and return-route files | `config/experience-*.yaml` |

The e2e secrets are generated per run by `scripts/e2e/run.sh` and never committed; the dev blueprint's client secret (`brain-dev-client-secret`) is a development value, as before.

## Findings

- authentik derives its issuer from the request `Host`; every server-to-IdP call therefore sends the public host through the back-channel base URL. Verified end to end through the recorder.
- Production composition (ingress, TLS, secret management, key rotation procedure) is F0026 and is not claimed here. The ADRs stay Proposed until then.
