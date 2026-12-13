# F0013 Feature Evidence

## Run Summary

Feature F0013 — Insurance Core GL ontology is complete and archived. Run 2026-12-11-b713d54f, policy 2026-12-05. Seven stories / 46 acceptance criteria and all 49 required story-role signoffs pass. Explicit operator G4 approval: `approve`, 2026-12-12.

## Status

Approved. G0 through G8 are completed in gate-state.json. Archived feature: planning-mds/features/archive/F0013-insurance-core-gl-ontology. latest-run.json points to this run; exactly one approved feature-completion manifest exists. Planning approvals remain independent.

## Evidence Index

- evidence-manifest.json — approved manifest, exact scope, changed paths and role/gate results.
- feature-action-execution.md — gate timeline and final completion record.
- g0-assembly-plan-validation.md and kg-reconciliation.md — Architect plan and as-built graph evidence.
- test-plan.md, test-execution-report.md and coverage-report.md — all 46 observed ACs and raw executed proof.
- deployability-check.md and g2-deployability-check.md — corrected cold-image/offline proof.
- code-review-report.md — APPROVED, initial CR-1 repaired and independently verified.
- security-review-report.md — PASS WITH RECOMMENDATIONS, actual four-class scan evidence.
- gate-decisions.md, signoff-ledger.md and pm-closeout.md — explicit approval, 49 signoffs, archive and accepted maintenance.
- artifacts/ — durable raw test, coverage, diff, scan, graph and archive/publication receipts.
- commands.log and lifecycle-gates.log — actual commands, exit codes, retries and final validation.

## Validation Summary

All G0–G8 checks pass, including forced G2 revalidation after review repair, final closeout evidence, scoped trackers and plain KG freshness validation. 2,432 engine regression cases have observed passing outcomes after the exact three unchanged restore cases passed with restored Docker/bridge access; initial failed attempts remain visible. Settled module/GL/example proofs pass 31/23/95 cases, with strict RDF and zero skips in those selections. Shared conformance passes 604 cases / 1,812 consumer results; frontend lint/build, 60 regressions and 19 contract tests pass. Focused selections overlap and are not summed.

Authored changed executable coverage is 388/404 (96.04%); generated 375/375 (100%); combined 763/779 (97.95%), with zero unmeasured source. Independent corrected review passes 107 tests and 13 boundary assertions. Cold-image checks pass offline without a source mount, and generated examples reproduce after the actual archive move.

G7 binds all 23 touched source paths, with planning recall 1.0 (15/15 existing modified files predicted, no misses). The authorization caller trace is repaired; final generated KG layers and post-archive coverage are validated. Unused declared edge-type warnings are advisory; scoped tracker validation reports zero warnings/errors.

## Open Follow-ups

F0013-SEC-01 was accepted as medium, non-blocking maintenance at closeout and subsequently resolved on 2026-12-12 by operator-requested repository dependency maintenance. The original December 19 target is superseded; see the [maintenance resolution](../../maintenance/2026-12-12-frontend-dev-dependencies/README.md). Original scan severities and approval records remain intact. F0013-SEC-02 was resolved at G7; no caller-trace work remains. No F0013 AC is deferred, no orphan story is archived, and no waiver is used. ADR-0084 remains Proposed.

This run is complete. Historical failed attempts and helper position-label issues remain recorded for audit. No new run or additional operator approval is needed to represent this completed action.

## Publication CI Follow-up

PR #85 exposed a narrow typing/pin-validator/checkout-history delta after approved closeout. Its current verification and graph receipt are recorded in [the CI follow-up](../../maintenance/2026-12-12-frontend-dev-dependencies/ci-followup.md). Original G0–G8 evidence remains historical; current source reconciliation includes the extra validator files and explicitly reports the revised planning recall. No API, ontology release or business semantics changed.
