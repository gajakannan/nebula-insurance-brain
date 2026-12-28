# Artifact Trace

## Inputs & Artifacts

- Product: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. Framework: `/home/gajap/uSandbox/repos/nebula/nebula-agents`.
- Feature prefix for unqualified evidence citations: `planning-mds/features/F0018-canonical-commit-service-and-action-authorization/`.
- Required framework action/role context loaded; product instructions preserved in [product-context](artifacts/product-context.txt).
- Initial hashes: [review-input-snapshot.json](artifacts/diffs/review-input-snapshot.json), 32 raw feature/governance inputs.
- Routing: artifacts/review-sessions/*-feature-lookup.log, exact F0018 target with zero binding gaps. Bounded omitted routes do not constitute ambiguous target resolution.
- Prior planning approval inspected by exact reference from current STATUS: runs/2026-12-28-1668e166/evidence-manifest.json and gate-decisions.md. No prior verdict/approval substitutes for current raw review.

## Run Environment

The session starts at `/home/gajap/uSandbox/repos/nebula`; framework scripts live under its nebula-agents child.
The first resolver invocation from the session root failed with exit 2; scoped framework-script discovery found the correct path, then resolution passed before product discovery.
Absolute telemetry CWDs distinguish framework and product executions in the shared workspace.
Bootstrap commands issued before commands.log existed were backfilled with the time of recording; their timestamps are not asserted execution timestamps. Subsequent commands have wrapper-captured start timestamps and preserved output. Parallel command appends use a file lock. The run date and suffix were generated once with secrets.token_hex(4).
No AGENTS.md existed at the checked ancestor/repository entry points. No secrets were needed.

## Reviewer read sets and final verification

- PM: initial 32-file package/governance snapshot and artifacts/requirements-inventory.json (10 stories, 70 numbered ACs), plus cited commit-design/worked-example/current approval sections.
- Architect: artifacts/architecture-read-set.json and artifacts/architecture-readiness.md; 34/34 supplied structural examples validated with local-only schema references and format checking.
- Code Reviewer: artifacts/buildability-inspected-files.json and artifacts/buildability-challenge.md; exact immutable F0011 carry-in, current runtime seams and hotspot outputs inspected.
- PR2: six core command receipts in artifacts/test-results/; required product-check raw output/result and input hashes in artifacts/project-checks/. Core stdout/stderr are not retained by the driver; receipts cite actual exit records and journal state.
- Policy: artifacts/review-sessions/*-pr4-policy.log, computed with review-family plan variant; zero critical and one high gives CONDITIONALLY READY.
- Read-only verification: artifacts/review-verification.json and before/after Git status in artifacts/diffs/. All 32 initial input hashes are unchanged; product Git status contains only this base run and framework status is clean. No feature evidence manifest was created.
- Command telemetry JSONL shape/timezones and framework secret-pattern scan passed. No credential was used or exposed. Later final gate/log commands are retained by the same logger.
