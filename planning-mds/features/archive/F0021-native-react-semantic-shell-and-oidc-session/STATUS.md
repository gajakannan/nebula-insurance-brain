# F0021 — Native React semantic shell + OIDC/session contract and safe re-auth behavior — Status

**Overall Status:** Done — feature run `2026-11-28-47f4da29` closed G0–G8 on 2026-11-28 (operator approved at G4); archived
**Last Updated:** 2026-11-28
**Plan Run:** `2026-11-27-6cda122a` (A+B, new)
**Phase A:** Approved 2026-11-27 (`approve-phase-a`); rework approved 2026-11-28 (`approve-phase-a`, run `2026-11-28-831962b8`: PM-01 layouts, S0005 AC7 end-session outcomes, S0008 read-only throttle, S0009 per-browser proof, R1/R2 wording)
**Phase B:** Approved 2026-11-27 (`approve-phase-b`, confirming R1 and R2); design in [assembly plan](feature-assembly-plan.md) and accepted [ADR-0082](../../../architecture/decisions/ADR-0082-bff-session-runtime-and-shell-foundation.md); rework approved 2026-11-28 (`approve-phase-b`, run `2026-11-28-831962b8`: ARCH-01/02/03, BUILD-01/02)
**Implementation:** Done — built and verified in feature run `2026-11-28-47f4da29`; 55 of 55 ACs proven (engine, shell and a real-browser suite in Chromium and Firefox). Merged as #72 (`acde3cf`). ADR-0051 and ADR-0082 were accepted on 2026-11-29 (decision run `2026-11-29-9c1e5b7a`).

## Story Checklist

| Story | Title | Status |
|---|---|---|
| F0021-S0001 | [Sign in through the BFF with an opaque session](F0021-S0001-sign-in-through-the-bff-with-an-opaque-session.md) | Done |
| F0021-S0002 | [Protect cookie-authenticated calls with CSRF and origin checks](F0021-S0002-protect-cookie-authenticated-calls-with-csrf-and-origin-checks.md) | Done |
| F0021-S0003 | [Renew once and bound session lifetime](F0021-S0003-renew-once-and-bound-session-lifetime.md) | Done |
| F0021-S0004 | [Re-authenticate without losing work or replaying mutations](F0021-S0004-re-authenticate-without-losing-work-or-replaying-mutations.md) | Done |
| F0021-S0005 | [Log out with upstream revocation and cache hygiene](F0021-S0005-log-out-with-upstream-revocation-and-cache-hygiene.md) | Done |
| F0021-S0006 | [Show identity and knowledge-base context in the shell](F0021-S0006-show-identity-and-knowledge-base-context-in-the-shell.md) | Done |
| F0021-S0007 | [Provide the route seam and rehost the review panel](F0021-S0007-provide-the-route-seam-and-rehost-the-review-panel.md) | Done |
| F0021-S0008 | [Throttle rejected credentials](F0021-S0008-throttle-rejected-credentials.md) | Done |
| F0021-S0009 | [Prove session transport and mutation continuity](F0021-S0009-prove-session-transport-and-mutation-continuity.md) | Done |

## Story × Role Progress

Cells: not-started / in-progress / done / not-in-scope; review columns resolve to PASS/FAIL in the feature action. No AI/model scope.

| Story | Backend | Frontend | AI | QA | Code Review | Security | DevOps | Overall |
|---|---|---|---|---|---|---|---|---|
| F0021-S0001 | done | done | not-in-scope | done | APPROVED WITH RECOMMENDATIONS | PASS | done | Done |
| F0021-S0002 | done | done | not-in-scope | done | APPROVED WITH RECOMMENDATIONS | PASS | not-in-scope | Done |
| F0021-S0003 | done | done | not-in-scope | done | APPROVED WITH RECOMMENDATIONS | PASS | not-in-scope | Done |
| F0021-S0004 | not-in-scope | done | not-in-scope | done | APPROVED WITH RECOMMENDATIONS | PASS | not-in-scope | Done |
| F0021-S0005 | done | done | not-in-scope | done | APPROVED WITH RECOMMENDATIONS | PASS | not-in-scope | Done |
| F0021-S0006 | done | done | not-in-scope | done | APPROVED WITH RECOMMENDATIONS | PASS | not-in-scope | Done |
| F0021-S0007 | not-in-scope | done | not-in-scope | done | APPROVED WITH RECOMMENDATIONS | PASS | done | Done |
| F0021-S0008 | done | done | not-in-scope | done | APPROVED WITH RECOMMENDATIONS | PASS | not-in-scope | Done |
| F0021-S0009 | done | done | not-in-scope | done | APPROVED WITH RECOMMENDATIONS | PASS | done | Done |

## Backend Progress

- [x] BFF sign-in, session store and cookie (S0001)
- [x] CSRF/origin checks and outcome taxonomy (S0002)
- [x] Coalesced renewal and server-enforced session bounds (S0003)
- [x] Logout with upstream revocation and end-session (S0005)
- [x] Session endpoint with memberships, active knowledge base and flags (S0006, S0007)
- [x] Rejected-credential throttling (S0008)

## Frontend Progress

- [x] Shell frame, Home, selector and error screens (S0006)
- [x] Session-expired dialog, popup re-auth and re-confirmation (S0004)
- [x] Cache hygiene on every trigger (S0005)
- [x] Route/flag/lazy-load seam and rehosted Review Panel (S0007)

## Cross-Cutting

- [x] Real-browser proof of §121.2 items 8 and 9 (S0009): 28 of 28 specs pass in Chromium and Firefox
- [x] WCAG 2.2 AA, zero serious/critical axe violations (A2)
- [x] At least 80% changed executable-code coverage

## Deferred Follow-ups

Carried from the G3 reviews and accepted by the PM at G8 (see `pm-closeout.md` in the run folder): CR-F0021-L1 to L5 and SEC-F0021-L1 to L5. The main ones: shell security headers, session retention and a dev-stack display-name seed belong to F0026; ADR-0051/0082 acceptance is a separate operator decision.

## Required Role Matrix

Architect set the matrix below at feature G0 for a runtime-bearing, security-sensitive feature (new migration, session transport, CSRF, token storage). Signoff occurred at G5 of run `2026-11-28-47f4da29`.

| Role | Required | Why Required | Set By | Date |
|---|---|---|---|---|
| Quality Engineer | Yes | All 55 ACs, PostgreSQL and real-browser proof in two browsers, coverage | Architect | 2026-11-28 |
| Code Reviewer | Yes | BFF request pipeline, renewal and logout concurrency, shell state handling | Architect | 2026-11-28 |
| Security Reviewer | Yes | Token custody, CSRF/origin, return routes, throttle, key ring | Architect | 2026-11-28 |
| DevOps | Yes | Migration 0018, confidential client, e2e composition, env contract | Architect | 2026-11-28 |
| Architect | Yes | ADR-0082, shared `AuthenticationEvent` semantics, contract bundle, KG bindings | Architect | 2026-11-28 |

## Story Signoff Provenance

Appended by the feature action. Append-only.

| Story | Role | Reviewer | Verdict | Evidence | Date | Notes |
|---|---|---|---|---|---|---|
| F0021-S0001 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/test-execution-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0001 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/code-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0001 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/security-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0001 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/deployability-check.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0001 | Architect | Claude (Sonnet 5.5) / Architect | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/architect-implementation-review.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0002 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/test-execution-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0002 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/code-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0002 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/security-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0002 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/deployability-check.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0002 | Architect | Claude (Sonnet 5.5) / Architect | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/architect-implementation-review.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0003 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/test-execution-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0003 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/code-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0003 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/security-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0003 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/deployability-check.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0003 | Architect | Claude (Sonnet 5.5) / Architect | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/architect-implementation-review.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0004 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/test-execution-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0004 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/code-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0004 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/security-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0004 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/deployability-check.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0004 | Architect | Claude (Sonnet 5.5) / Architect | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/architect-implementation-review.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0005 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/test-execution-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0005 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/code-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0005 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/security-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0005 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/deployability-check.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0005 | Architect | Claude (Sonnet 5.5) / Architect | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/architect-implementation-review.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0006 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/test-execution-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0006 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/code-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0006 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/security-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0006 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/deployability-check.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0006 | Architect | Claude (Sonnet 5.5) / Architect | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/architect-implementation-review.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0007 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/test-execution-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0007 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/code-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0007 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/security-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0007 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/deployability-check.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0007 | Architect | Claude (Sonnet 5.5) / Architect | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/architect-implementation-review.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0008 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/test-execution-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0008 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/code-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0008 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/security-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0008 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/deployability-check.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0008 | Architect | Claude (Sonnet 5.5) / Architect | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/architect-implementation-review.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0009 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/test-execution-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0009 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/code-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0009 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/security-review-report.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0009 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/deployability-check.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
| F0021-S0009 | Architect | Claude (Sonnet 5.5) / Architect | PASS | `planning-mds/operations/evidence/runs/2026-11-28-47f4da29/architect-implementation-review.md` | 2026-11-28 | PM verified the role evidence after the G4 operator approval |
