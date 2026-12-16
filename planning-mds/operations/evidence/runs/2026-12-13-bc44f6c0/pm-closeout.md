# PM Closeout — F0013-insurance-core-gl-ontology run 2026-12-13-bc44f6c0

- Reviewer: Claude / Product Manager
- Date: 2026-12-14
- Run: drift-reconcile, `rerun_of` `2026-12-11-b713d54f`, triggered by feature review `2026-12-13-89b8cdfd`
- Source: base `85d19c2`, head `1de6d09`

## Final Story Status

All seven stories (S0001–S0007) are **Done**. 46 of 46 ACs are Passed, each mapped to passing proof nodes in this run (`artifacts/test-results/ac-proof-map.json`). The 49 required story/role signoffs are recorded in `signoff-ledger.md` and in STATUS's Story Signoff Provenance.

## Archive Decision

F0013 stays archived at `planning-mds/features/archive/F0013-insurance-core-gl-ontology`. The archive-move checkpoint is a verified no-op: the folder was already archived, and no path moves. At this checkpoint the PM verified the G7 graph without re-authoring it and made the tracker updates below. This run supersedes `2026-12-11-b713d54f` through `patch-prior-manifest.py`; `latest-run.json` then points here.

## Deferred Follow-ups

- **F0013-SEC-R8** (medium, outside F0013, predates it): rotate any environment that used the F0001 local Authentik credentials. The values remain in git history. They were redacted in commit `c6b4ad3`. Owner: operator, with DevOps + Security.
- **F0013-SEC-R7** (low, outside F0013): the KG caller extraction misses the FactSlotService.resolve and document_dates authorization-gate callers. Owner: Architect.
- **F0013-SEC-R9, host half** (low, outside F0013): add hashes to CI's host `pip install -e '.[test,semantic-rdf]'`. Owner: DevOps.
- **RM-12:** adopt nebula-agents commit `77e75e8` (`check-code-quality.py` file arguments) with the next framework pin bump. Owner: DevOps.

## Recommendation Acceptances

- Accepted: Code Reviewer / CR-R6: confirm at G4 ADR-0084 acceptance that any basis-qualified money predicate is a nonnegative coverage amount, so later line-of-business modules use another qualifier for signed amounts — low, non-blocking; resolved by the operator's `Accept ADR-0084` decision at G4 (2026-12-14), recorded in the ADR. Owner: Architect; follow-up: none open. Accepted by Claude / Product Manager on 2026-12-14.
- Accepted: Security Reviewer / Rotate any environment that used the F0001 local Authentik secret key/bootstrap password and redact the two retained F0001 gitleaks reports (F0013-SEC-R8, outside F0013 scope, escalated to the operator) — medium, non-blocking, outside F0013. Redaction done in commit c6b4ad3; rotation is operator-owned. Owner: operator with DevOps + Security; follow-up: F0013-SEC-R8. Accepted by Claude / Product Manager on 2026-12-14 following explicit operator approval (`Redact + track`).
- Accepted: Security Reviewer / Capture FactSlotService.resolve and document_dates mutate callers of the authorization gate in the KG symbol extractor or bindings (F0013-SEC-R7) — low, non-blocking, outside F0013. Owner: Architect; follow-up: F0013-SEC-R7. Accepted by Claude / Product Manager on 2026-12-14.
- Accepted: Security Reviewer / Hash-lock the CI host semantic-rdf extra installed by product-gates (F0013-SEC-R9 host half) — low, non-blocking, outside F0013. Owner: DevOps; follow-up: F0013-SEC-R9. Accepted by Claude / Product Manager on 2026-12-14.

No waiver is used. The SEC-01 advisories are resolved, not accepted: raw severities were 1 critical, 3 high and 1 low, now reclassified (FR-PM-06), and the re-audit shows 0.

## Tracker Updates

| Finding | Update |
|---|---|
| FR-PM-04 | `acceptance-criteria-checklist.md`: all 46 rows are `[x] Passed (2026-12-13-bc44f6c0)`, citing the proof map |
| FR-PM-05 | `BLUEPRINT.md`: all seven F0013 stories are `— Done`; F0013 is removed from "remaining — Now" |
| FR-PM-07 | The SEC-01 resolution is recorded in STATUS (Deferred section), the BLUEPRINT §4.21 paragraph, and the KG feature shard `completion_state`, which regenerates ROADMAP and REGISTRY |
| FR-PM-08 | `GETTING-STARTED.md`: stale "reviews in progress / approval pending" replaced |
| ADR-0084 | Status Accepted (operator decision at G4), recorded in the ADR, the adr:0084 node note, BLUEPRINT, README and GETTING-STARTED |
| STATUS | Overall status, current feature run and Last Updated refreshed; 49 re-signoff rows appended |
| README | The archive note points to this run and to the feature review |

## Validator Results

Recorded in `lifecycle-gates.log` and `gate-state.json` by the G8 runner (compile, prior-manifest supersession, `latest-run.json`, coverage write, drift, telemetry, closeout evidence, trackers, plain KG validate).

## Result

**APPROVED.** F0013 is Done and archived, re-proved on a committed head. All 37 feature-review findings are resolved or have owners: the outside-scope R7, R8 and R9-host items are owned and accepted above.
