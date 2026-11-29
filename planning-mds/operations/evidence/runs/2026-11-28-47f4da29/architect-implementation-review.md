# Architect Implementation Review — F0021, run 2026-11-28-47f4da29

- Reviewer: Claude (Sonnet 5.5) / Architect
- Date: 2026-11-28
- Verdict: PASS

Result: PASS

## Conformance to the approved plan and ADR-0082

| Decision | As built |
|---|---|
| D1 one deployable, BFF in the engine, same-origin `/api` | Yes; routes mounted only with client secret and key ring |
| D2 authorization code + PKCE, confidential client | Yes; `client_secret_basic`; the e2e proof runs against authentik 2026.2.0 |
| D3 AES-256-GCM key ring, encrypted CSRF secret | Yes |
| D5 request pipeline | Yes, in `current_principal`; renewal is step 5 |
| D6 coalesced renewal | Yes; one grant per burst proved with 20 parallel requests |
| D7 logout, revocation, end-session | Yes, Option A (custom invalidation flow; return bound by a cookie); outcomes `completed`, `unconfirmed`, `failed` each proved |
| D8 popup re-authentication | Yes; one hardening added (a late signal after the popup closes is accepted for a grace period) |
| D9 throttle | Yes; clarified that `csrf_rejected` and `ambiguous_credentials` count |
| D10 session endpoint, D11 return routes, D12 shell stack | Yes |

## Shared-semantics changes (blast radius)

- `AuthenticationEvent` gained optional `session_id`, `cause`, `client_key`, and the schema's reason enum gained 12 values. Additive; consumers are the persistence sink, the contract test and the audit protocol. `blast.py` found no KG bindings for the schema or `authx.py`; the KG binds the new BFF capability at G7.
- Contract bundle: three resources added (32 total), OpenAPI 0.7.0 equals the actual routes (route-enumeration tests updated).
- `uri` formats in two new schemas became `uri-reference` (profile limit).

## Deviations recorded

1. No test-only engine setting for access-token skew; the suite forces expiry through the database.
2. S0005 AC7 wording changed to match authentik's behaviour (PM approval pending).
3. The throttle allowance is raised to 500 in the e2e composition only.

## Open items carried

ADR-0051 and ADR-0082 remain Proposed until production composition (F0026) and the S0009 proof are accepted by the operator.
