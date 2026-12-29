# F0018 acceptance-criteria checklist

**Status:** Phase A requirements clarified; Q1/Q2 confirmed by operator “yes to both” on 2026-12-27; Phase A approved by operator token `approve-phase-a`. Phase B approved by operator `approve-phase-b` on 2026-12-27 after green G4/G5 pre-approval validation. This is a specification-quality checklist, not implementation evidence.

- [x] Every story names a specific existing persona and testable user value.
- [x] Every story has seven numbered ACs with successful and refused/error cases.
- [x] Every mutation names its entry, current-role restrictions, persisted outcome and fresh-read/audit evidence.
- [x] Existing temporal, information-state, review/content-binding and non-disclosure contracts are preserved.
- [x] Ten stories cover source policy, current authority, review separation, refusal persistence, atomicity/replay, outbox, derivations, lifecycle, DB isolation and delivery proof.
- [x] No UI is justified in the PRD; no screen rendering can satisfy a required mutation.
- [x] No runtime completion, production latency target, legal precedence or formal ADR acceptance is fabricated.
- [x] Q1 resolved: explicit authorized operator source-family/context attestation, separate from document classification.
- [x] Q2 resolved: matching approved policy required before referred acceptance; no ordinary-review override.
- [x] G1/G2 completed through run-gate.py; strict story, tracker-only and semantic-example reference checks pass after clarification edits.
- [x] Explicit G3 Phase A approval token `approve-phase-a` recorded in gate-decisions.md (2026-12-27).

## AC-to-evidence obligations for the later feature action

| Story | AC range | Required observed proof |
|---|---|---|
| [F0018-S0001](F0018-S0001-release-and-apply-source-authority-policy.md) | AC1–AC7 | Policy applicability/approval matrix; requested-versus-issued example; zero-effect unknown/conflict cases |
| [F0018-S0002](F0018-S0002-enforce-current-authority-at-canonical-commit.md) | AC1–AC7 | Current permission/source closure and revoked-source negatives, exact revisions, restrictions on later evidence |
| [F0018-S0003](F0018-S0003-revalidate-reviewed-proposals-before-acceptance.md) | AC1–AC7 | Review/commit actor separation, stale/duplicate decisions, ADR-0083 content/time binding |
| [F0018-S0004](F0018-S0004-persist-refusal-reasons-and-review-referrals.md) | AC1–AC7 | Durable refusal/review rows after rollback, safe error taxonomy, referral deduplication and audit failure |
| [F0018-S0005](F0018-S0005-commit-atomically-under-retry-and-concurrency.md) | AC1–AC7 | PostgreSQL rollback at each write, key mismatch/replay/current access, two-session race, temporal matrix |
| [F0018-S0006](F0018-S0006-deliver-rebuildable-projections-from-outbox.md) | AC1–AC7 | Kill/restart before and after delivery, idempotent per-consumer acknowledgement, canonical read fallback |
| [F0018-S0007](F0018-S0007-retain-exact-derivation-dependencies.md) | AC1–AC7 | Exact-version lineage, ownership/cycle/access refusal, atomic link persistence, no producer/dataset invention |
| [F0018-S0008](F0018-S0008-record-distinct-lifecycle-events-and-tombstones.md) | AC1–AC7 | Four-event semantic matrix, content-free tombstone, current unavailability, truthful downstream status |
| [F0018-S0009](F0018-S0009-enforce-database-isolation-with-runtime-roles.md) | AC1–AC7 | Actual-role privilege proof, table/policy coverage, two-tenant/two-KB tests, pooling/bootstrap and migration failure |
| [F0018-S0010](F0018-S0010-prove-compatible-canonical-commit-delivery.md) | AC1–AC7 | F0011 consumer/conformance inventory, all-AC evidence, regression, migration proof and >=80% changed-line coverage |

All 70 ACs require observed evidence later. No AC checkbox is checked by planning. The Architect supplies exact contracts, expected fixtures, proof commands and role matrix after Phase A approval.
