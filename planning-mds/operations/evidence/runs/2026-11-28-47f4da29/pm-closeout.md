# PM Closeout — F0021-native-react-semantic-shell-and-oidc-session run 2026-11-28-47f4da29

- Role: Product Manager
- Reviewer: Claude (Sonnet 5.5) / Product Manager
- Date: 2026-11-28

Result: APPROVED

## Final Story Status

All nine stories are Done and all 55 ACs have observed runtime evidence (`test-plan.md` traceability; `test-execution-report.md`; 28 of 28 real-browser specs in Chromium and Firefox). The Story × Role matrix shows every in-scope cell done or PASS; AI is not in scope. Forty-five provenance rows (5 roles × 9 stories) were appended to STATUS.md and mirror `signoff-ledger.md`. No story is orphaned. The S0005 AC7 wording (Option A, authentik's actual end-session behaviour) was put to the operator at G4 and approved with the gate.

## Archive Decision

Archived. The folder moved with `git mv` from `planning-mds/features/F0021-native-react-semantic-shell-and-oidc-session/` to `planning-mds/features/archive/F0021-native-react-semantic-shell-and-oidc-session/`. Post-move repairs:

- **Feature-local links:** every relative link was moved one level deeper (script check: zero broken links); the OpenAPI `$ref` in `bff-api-design.yaml` was repointed.
- **Inbound references** repointed in BLUEPRINT.md, ADR-0082, `architecture/data-model.md`, the migration 0018 docstring and the F0021 KG shard; REGISTRY, ROADMAP and STORY-INDEX regenerated from source.
- **History:** evidence from earlier runs keeps its recorded paths. The manifest keeps `feature_path_at_run_start`.

## Deferred Follow-ups

| Item | Owner | Follow-up |
|---|---|---|
| ADR-0051 and ADR-0082 acceptance (proofs met; see `architect-implementation-review.md`) | Operator | Explicit operator decision; both stay Proposed until then |
| Production composition: shell response headers (frame-ancestors, script CSP, HSTS), TLS, key-ring rotation, session-row retention, throttle behind a real proxy | DevOps | F0026 hardening |
| Dev-stack seed for tenant and knowledge-base display names (e2e seed has them) | DevOps | Next dev-stack change |
| `hint.py`/`blast.py` ran only for the shared `AuthenticationEvent` change | Architect | Run both before the first code edit in F0022 |
| F0022 and F0023 build on the shell route seam and the rehosted review panel | Owning features | Planned feature boundaries |
| No commit exists; the branch carries the working tree | Operator | Commit and PR on the operator's instruction |

## Recommendation Acceptances

The Code Reviewer verdict is `APPROVED WITH RECOMMENDATIONS`. The five recommendations meet the §15 closeout-passing conditions:

- they are non-blocking and deferred;
- their severity is low;
- each names an owner and a follow-up;
- each has a PM acceptance below;
- no blocking language accompanies the passing verdict.

The five low Security findings carry a plain PASS verdict and need no §15 acceptance. They are acknowledged below with owners.

- Accepted: CR-F0021-L1 split `browser_sessions.py` into attempts, sessions and end-session modules — low, deferred to F0026 retention work (owner Backend). Accepted by the Product Manager on 2026-11-28 after the operator's G4 approval.
- Accepted: CR-F0021-L2 extract a `session_auth` module from `deps.py` — low, deferred to the next change to `deps.py` (owner Backend). Accepted by the Product Manager on 2026-11-28 after the operator's G4 approval.
- Accepted: CR-F0021-L3 seed tenant and knowledge-base display names in the regular dev stack — low, deferred to the next dev-stack change (owner DevOps). Accepted by the Product Manager on 2026-11-28 after the operator's G4 approval.
- Accepted: CR-F0021-L4 add the shared shadcn `ui/` primitives when more dialogs arrive — low, deferred to the next feature that adds a dialog (owner Frontend). Accepted by the Product Manager on 2026-11-28 after the operator's G4 approval.
- Accepted: CR-F0021-L5 document that the e2e and dev stacks publish the same ports — low, deferred to already in the compose header; mention it in the e2e README (owner DevOps). Accepted by the Product Manager on 2026-11-28 after the operator's G4 approval.
- Acknowledged (Security PASS): SEC-F0021-L1 shell response headers belong to the ingress — low (owner DevOps, F0026).
- Acknowledged (Security PASS): SEC-F0021-L2 NAT users share a throttle allowance — low, configurable (owner Backend).
- Acknowledged (Security PASS): SEC-F0021-L3 `completed` records a browser return, not an IdP confirmation — low, accepted residual in ADR-0082 D7 (owner Architect).
- Acknowledged (Security PASS): SEC-F0021-L4 session rows are retained until F0026 sets retention; they hold no token after ending — low (owner Backend).
- Acknowledged (Security PASS): SEC-F0021-L5 the e2e stack widens the throttle allowance; the control is proved by engine tests — low (owner QE).

Story-level acceptances for the Code Reviewer rows in STATUS.md:

- Accepted: F0021-S0001-Code Reviewer — APPROVED WITH RECOMMENDATIONS for this story; recommendations CR-F0021-L1 to CR-F0021-L5 (low, deferred, owners named) accepted by the Product Manager on 2026-11-28
- Accepted: F0021-S0002-Code Reviewer — APPROVED WITH RECOMMENDATIONS for this story; recommendations CR-F0021-L1 to CR-F0021-L5 (low, deferred, owners named) accepted by the Product Manager on 2026-11-28
- Accepted: F0021-S0003-Code Reviewer — APPROVED WITH RECOMMENDATIONS for this story; recommendations CR-F0021-L1 to CR-F0021-L5 (low, deferred, owners named) accepted by the Product Manager on 2026-11-28
- Accepted: F0021-S0004-Code Reviewer — APPROVED WITH RECOMMENDATIONS for this story; recommendations CR-F0021-L1 to CR-F0021-L5 (low, deferred, owners named) accepted by the Product Manager on 2026-11-28
- Accepted: F0021-S0005-Code Reviewer — APPROVED WITH RECOMMENDATIONS for this story; recommendations CR-F0021-L1 to CR-F0021-L5 (low, deferred, owners named) accepted by the Product Manager on 2026-11-28
- Accepted: F0021-S0006-Code Reviewer — APPROVED WITH RECOMMENDATIONS for this story; recommendations CR-F0021-L1 to CR-F0021-L5 (low, deferred, owners named) accepted by the Product Manager on 2026-11-28
- Accepted: F0021-S0007-Code Reviewer — APPROVED WITH RECOMMENDATIONS for this story; recommendations CR-F0021-L1 to CR-F0021-L5 (low, deferred, owners named) accepted by the Product Manager on 2026-11-28
- Accepted: F0021-S0008-Code Reviewer — APPROVED WITH RECOMMENDATIONS for this story; recommendations CR-F0021-L1 to CR-F0021-L5 (low, deferred, owners named) accepted by the Product Manager on 2026-11-28
- Accepted: F0021-S0009-Code Reviewer — APPROVED WITH RECOMMENDATIONS for this story; recommendations CR-F0021-L1 to CR-F0021-L5 (low, deferred, owners named) accepted by the Product Manager on 2026-11-28

## Tracker Updates

- **STATUS.md:** Overall Done; story checklist Done; Story × Role matrix final; Required Role Matrix; 45 provenance rows; deferred follow-ups.
- **Stories S0001–S0009:** status Done; AC and Definition-of-Done boxes checked.
- **Other feature docs:** acceptance-criteria-checklist.md all rows checked; README, PRD, GETTING-STARTED updated.
- **Trackers:** KG shard `kg-source/features/F0021.yaml` (path, `archived-done`, Archived, Completed, `archived_date`, `completion_state`); REGISTRY and ROADMAP regenerated; STORY-INDEX regenerated; BLUEPRINT labels set to Done.

## Validator Results

Recorded in `lifecycle-gates.log` and `commands.log`: the G8 operations (compile, `patch-prior-manifest`, `latest-run.json`, coverage report, drift, telemetry, closeout and tracker validation, KG validate).
