# F0010 remediation — 2026-12-07-f3dec3e8

## Run Summary

Repairs independent audit 2026-12-07-bd6422fb: durable history actor attribution with immutable-v1-compatible result v2; exact temporal copying for reviewed missing corrections; complete PostgreSQL CI selection; all three accepted code recommendations; final proof, feature docs and receiving handoffs. Original run 2026-11-30-119eb5ab is retained as superseded completion history; only its manifest status is patched by the required supersession procedure.

## Status

approved — implementation, tests and independent reviews pass; operator G4 approval and formal ADR-0083 acceptance recorded 2026-12-07. The new latest-run is published after prior-manifest supersession during G8.

## Evidence Index

- evidence-manifest.json, action-context.md, gate-decisions.md, artifact-trace.md, commands.log and lifecycle-gates.log.
- g0-assembly-plan-validation.md; g1-runtime-preflight.md; g2-self-review.md; deployability-check.md.
- test-plan.md; test-execution-report.md; coverage-report.md; code-review-report.md; security-review-report.md.
- artifacts/review/: independent peer reports; artifacts/test-results/: full JUnit, targeted restore retries, final disposition and actual language conformance outputs.
- artifacts/coverage/final-engine.json; artifacts/security/: fresh four-class outputs and triage.

## Validation Summary

2330 pass after exact environment retries, 5 unchanged jobs skips, zero unresolved failures; all 41 F0010 cases pass. Seven changed handwritten modules >80% (90.62–100%). Shared conformance 576 cases/1728 results/zero mismatches. Ruff, formatting, mypy and generator check pass. Fresh dependency/secrets/SAST clean; DAST 0 fail/0 warn/119 pass, two raw information types triaged. Lifecycle validator pass/fail history is retained in lifecycle-gates.log.

## Open Follow-ups

No unresolved F0010 implementation finding or low recommendation. Operator approved closeout and accepted ADR-0083. Future F0018 process/runtime obligations remain in its README. PM disposition and completed validation are in pm-closeout.md and lifecycle-gates.log.
