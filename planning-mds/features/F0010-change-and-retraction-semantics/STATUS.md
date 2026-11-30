# F0010 — Change/retraction semantics — Status

**Overall Status:** Planned (plan-review `2026-11-29-af9f9bb4` CONDITIONALLY READY; rework run `2026-11-29-e0dafb48` approved; second plan-review `2026-11-29-ef72e359` CONDITIONALLY READY (3 High) repaired in run `2026-11-29-ca0d0b42`, approved 2026-11-29; fresh plan-review next)
**Last Updated:** 2026-11-29
**Plan Run:** `2026-11-29-010bdb00`
**Phase A:** Approved 2026-11-29 (`2026-11-29-010bdb00`, token `approve-phase-a`); rework (H-PM2, BC-01 scope, S0001 AC7, S0003 AC9–AC10, S0005 AC5–AC6) re-approved in `2026-11-29-e0dafb48` (token `approve-phase-a`)
**Phase B:** Approved 2026-11-29 (`2026-11-29-010bdb00`) — exact operator token `approve-phase-b` (assembly plan, proposed ADR-0083, contract inventory); G5 journal/manifest records post-approval validation/publication. Rework run `2026-11-29-e0dafb48` Phase B approved 2026-11-29 (`approve-phase-b`): ADR-0083 D3a/D4a/D8, change-reason-policy-v1. Second rework run `2026-11-29-ca0d0b42` Phase B approved 2026-11-29 (`approve-phase-b`): ADR-0083 D2 content binding, `answer_changed`, 14 refusal codes, 22 policy cases; supersedes `2026-11-29-e0dafb48` (H-PM3)

## Story Checklist

| Story | Title | Status |
|---|---|---|
| F0010-S0001 | [Define governed change reasons](F0010-S0001-define-governed-change-reasons.md) | Draft |
| F0010-S0002 | [Separate endorsement supersession from erroneous-extraction correction](F0010-S0002-separate-endorsement-supersession-from-correction.md) | Draft |
| F0010-S0003 | [Retract wrongly extracted values without rewriting history](F0010-S0003-retract-wrongly-extracted-values.md) | Draft |
| F0010-S0004 | [Keep source withdrawal, retraction, revocation and deletion distinct](F0010-S0004-keep-lifecycle-events-distinct.md) | Draft |
| F0010-S0005 | [Read change history under current authority](F0010-S0005-read-change-history-under-current-authority.md) | Draft |
| F0010-S0006 | [Prove compatible change-semantics delivery](F0010-S0006-prove-compatible-change-semantics-delivery.md) | Draft |

## Required Role Matrix

Architect set the matrix below for a runtime-bearing, security-sensitive feature (canonical write path, authorization-bound reads). No runtime signoff has occurred.

| Role | Required | Why Required | Set By | Date |
|---|---|---|---|---|
| Quality Engineer | Yes | All ACs, reason × state matrix, PostgreSQL race and migration proof | Architect | 2026-11-29 |
| Code Reviewer | Yes | Guard amendment and commit-path regression review | Architect | 2026-11-29 |
| Security Reviewer | Yes | Review-decision authority, non-disclosing reads, lifecycle separation | Architect | 2026-11-29 |
| DevOps | Yes | Migration 0019 preflight, rollback and CI contract gates | Architect | 2026-11-29 |
| Architect | Yes | ADR-0078 D8 amendment and ADR-0083 proof gates | Architect | 2026-11-29 |

## Story Signoff Provenance

Append-only. Empty until the feature action.

## Deferred Scope / Handoffs

F0018 owns review-to-commit orchestration, tombstones and RLS; F0020 owns new history routes; F0022/F0023 own UI; F0026 owns deletion/restore proof; F0056 owns derived invalidation; F0027 owns merges. See [PRD](PRD.md#scope--boundaries).

## Tracker Sync Checklist

- [x] Story index regenerated after story files were added.
- [x] Story and tracker validators pass before G3.
- [x] Architect removed the KG `coverage_excluded` and bound sources at G4 (run `2026-11-29-010bdb00`).
- [x] Explicit G3 token recorded (`approve-phase-a`).
- [x] Explicit G5 operator approval tokens recorded.
