# F0021 G0 — Assembly plan validation

Reviewer: Claude (Sonnet 5.5) / Architect
Date: 2026-11-28
Verdict: PASS (planning scope only; two runtime checks deferred, see below)
Run: 2026-11-28-47f4da29
Product: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain

Result: PASS

The approved Phase B plan, as reworked by plan run `2026-11-28-831962b8` (PR #71, `main` a93da86), is the implementation baseline. No new plan was authored; the existing plan was reconciled against the code at a93da86.

## Verified plan claims against code

| Plan claim | Code evidence | Result |
|---|---|---|
| Migration 0018 follows head `0017_f0012_ontology_releases` | `engine/migrations/versions/` ends at `0017_f0012_ontology_releases.py` | Holds |
| `current_principal` in `deps.py` is the bearer-only pipeline to be extended | `engine/apps/api/src/brain_api/deps.py:163` accepts only `Authorization: Bearer` and rejects via `_reject` | Holds |
| Nine existing `AuthenticationReason` values; twelve to be added | `brain_domain/authx.py:92-101` lists nine | Holds |
| `brain_security` has no `bff/` package yet | `brain_security/` has audit, casbin_adapter, delegation, evaluation, execution, identity_profile, principals | Holds (new package) |
| No `auth` or `session` routers exist | `brain_api/routes/` holds content, facts, reviews only | Holds (new routers) |
| Review Panel lives at `experience/src/review-panel/` and moves to `src/features/review-panel/` | directory present with `api.ts`, `ReviewPanel.tsx`, `__tests__` | Holds |
| Shell stack is not yet installed | `experience/package.json` has react 18, vite 6, vitest 5 only | Holds; Step 7 adds the stack |
| Dev blueprint exists for the confidential-client change | `docker/authentik/blueprints/nebula-brain-dev.yaml` | Holds |

## Scope split and dependencies

The eight build steps keep their order and checkpoints. Backend owns Steps 1 and 3–6, DevOps owns Step 2 and the e2e composition, Frontend owns Step 7, QE owns Step 8 and the negative fixtures. AI is out of scope. Dependency F0002 is shipped. The ADRs stay Proposed until S0009 passes.

Required Signoff Roles matrix in STATUS.md is confirmed: Quality Engineer, Code Reviewer, Security Reviewer, DevOps, Architect.

## Deferred runtime checks (not performed at G0)

The plan assigns two checks to feature G0:

- **R3**: verify against authentik 2026.2 that `default-invalidation-flow` ends the session, returns to `post_logout_redirect_uri` with `state`, and its error behavior; record the field names for post-logout redirect URIs and refresh-token rotation.
- **Firefox `Secure` cookie on `http://localhost`**: confirm, otherwise move both projects to the HTTPS profile.

Both need a running authentik and a real browser. This session has no Docker (the WSL integration is not enabled; `docker` is not on the PATH), no PostgreSQL and no authentik. These checks are therefore **not done**. They remain open prerequisites for Step 2 and Step 6 and must be recorded in G1 when the runtime is restored.

## Reconciliations carried to G5

R1 and R2 wording corrections were already applied in the rework run; no further plan/story conflict was found.
