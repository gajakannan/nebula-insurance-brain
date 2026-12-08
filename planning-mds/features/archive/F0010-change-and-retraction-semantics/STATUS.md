# F0010 — Change/retraction semantics — Status

**Overall Status:** Done / Archived — remediation approved 2026-12-07 in `2026-12-07-f3dec3e8` (G0–G8); ADR-0083 Accepted 2026-12-07. Original archive: 2026-11-30, run `2026-11-30-119eb5ab` (superseded completion history).
**Remediation:** `2026-12-07-f3dec3e8` — all audit fixes and CR-L1/L2/L3 implemented, independently reviewed, verified and operator approved. Current publication/validation is recorded in the run lifecycle log.
**Last Updated:** 2026-12-07
**Plan Run:** `2026-11-29-010bdb00`
**Phase A:** Approved 2026-11-29 (`2026-11-29-010bdb00`, token `approve-phase-a`); rework (H-PM2, BC-01 scope, S0001 AC7, S0003 AC9–AC10, S0005 AC5–AC6) re-approved in `2026-11-29-e0dafb48` (token `approve-phase-a`)
**Phase B:** Approved 2026-11-29 (`2026-11-29-010bdb00`) — exact operator token `approve-phase-b` (assembly plan, proposed ADR-0083, contract inventory); G5 journal/manifest records post-approval validation/publication. Rework run `2026-11-29-e0dafb48` Phase B approved 2026-11-29 (`approve-phase-b`): ADR-0083 D3a/D4a/D8, change-reason-policy-v1. Second rework run `2026-11-29-ca0d0b42` Phase B approved 2026-11-29 (`approve-phase-b`): ADR-0083 D2 content binding, `answer_changed`, 14 refusal codes, 22 policy cases; supersedes `2026-11-29-e0dafb48` (H-PM3)

## Story Checklist

| Story | Title | Status |
|---|---|---|
| F0010-S0001 | [Define governed change reasons](F0010-S0001-define-governed-change-reasons.md) | Done |
| F0010-S0002 | [Separate endorsement supersession from erroneous-extraction correction](F0010-S0002-separate-endorsement-supersession-from-correction.md) | Done |
| F0010-S0003 | [Retract wrongly extracted values without rewriting history](F0010-S0003-retract-wrongly-extracted-values.md) | Done |
| F0010-S0004 | [Keep source withdrawal, retraction, revocation and deletion distinct](F0010-S0004-keep-lifecycle-events-distinct.md) | Done |
| F0010-S0005 | [Read change history under current authority](F0010-S0005-read-change-history-under-current-authority.md) | Done |
| F0010-S0006 | [Prove compatible change-semantics delivery](F0010-S0006-prove-compatible-change-semantics-delivery.md) | Done |

## Required Role Matrix

Architect set the matrix below for a runtime-bearing, security-sensitive feature (canonical write path, authorization-bound reads). Original runtime signoffs were recorded on 2026-11-30. Remediation run `2026-12-07-f3dec3e8` has fresh passing reviews and explicit operator G4 approval. This append-only table retains earlier checkpoints; the latest row per story/role is the current signoff.

| Role | Required | Why Required | Set By | Date |
|---|---|---|---|---|
| Quality Engineer | Yes | All ACs, reason × state matrix, PostgreSQL race and migration proof | Architect | 2026-11-29 |
| Code Reviewer | Yes | Guard amendment and commit-path regression review | Architect | 2026-11-29 |
| Security Reviewer | Yes | Review-decision authority, non-disclosing reads, lifecycle separation | Architect | 2026-11-29 |
| DevOps | Yes | Migration 0019 preflight, rollback and CI contract gates | Architect | 2026-11-29 |
| Architect | Yes | ADR-0078 D8 amendment and ADR-0083 proof gates | Architect | 2026-11-29 |

## Story × Role Progress

Frontend: only generated contract assets changed; no UI. AI: no model call.

| Story | Backend | Frontend | AI | QA | DevOps | Code Review | Security | Overall |
|---|---|---|---|---|---|---|---|---|
| F0010-S0001 | done | not-in-scope | not-in-scope | done | done | PASS | PASS | Done |
| F0010-S0002 | done | not-in-scope | not-in-scope | done | done | PASS | PASS | Done |
| F0010-S0003 | done | not-in-scope | not-in-scope | done | done | PASS | PASS | Done |
| F0010-S0004 | done | not-in-scope | not-in-scope | done | done | PASS | PASS | Done |
| F0010-S0005 | done | not-in-scope | not-in-scope | done | done | PASS | PASS | Done |
| F0010-S0006 | done | not-in-scope | not-in-scope | done | done | PASS | PASS | Done |

## Story Signoff Provenance

Append-only. Recorded at G5 of feature run `2026-11-30-119eb5ab`.

| Story | Role | Reviewer | Verdict | Evidence | Date | Notes |
|---|---|---|---|---|---|---|
| F0010-S0001 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/test-execution-report.md | 2026-11-30 |  |
| F0010-S0001 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/code-review-report.md | 2026-11-30 | CR-L1/L2/L3 accepted at G8 |
| F0010-S0001 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/security-review-report.md | 2026-11-30 |  |
| F0010-S0001 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/deployability-check.md | 2026-11-30 |  |
| F0010-S0001 | Architect | Claude (Sonnet 5.5) / Architect | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/g0-assembly-plan-validation.md | 2026-11-30 |  |
| F0010-S0002 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/test-execution-report.md | 2026-11-30 |  |
| F0010-S0002 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/code-review-report.md | 2026-11-30 | CR-L1/L2/L3 accepted at G8 |
| F0010-S0002 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/security-review-report.md | 2026-11-30 |  |
| F0010-S0002 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/deployability-check.md | 2026-11-30 |  |
| F0010-S0002 | Architect | Claude (Sonnet 5.5) / Architect | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/g0-assembly-plan-validation.md | 2026-11-30 |  |
| F0010-S0003 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/test-execution-report.md | 2026-11-30 |  |
| F0010-S0003 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/code-review-report.md | 2026-11-30 | CR-L1/L2/L3 accepted at G8 |
| F0010-S0003 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/security-review-report.md | 2026-11-30 |  |
| F0010-S0003 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/deployability-check.md | 2026-11-30 |  |
| F0010-S0003 | Architect | Claude (Sonnet 5.5) / Architect | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/g0-assembly-plan-validation.md | 2026-11-30 |  |
| F0010-S0004 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/test-execution-report.md | 2026-11-30 |  |
| F0010-S0004 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/code-review-report.md | 2026-11-30 | CR-L1/L2/L3 accepted at G8 |
| F0010-S0004 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/security-review-report.md | 2026-11-30 |  |
| F0010-S0004 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/deployability-check.md | 2026-11-30 |  |
| F0010-S0004 | Architect | Claude (Sonnet 5.5) / Architect | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/g0-assembly-plan-validation.md | 2026-11-30 |  |
| F0010-S0005 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/test-execution-report.md | 2026-11-30 |  |
| F0010-S0005 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/code-review-report.md | 2026-11-30 | CR-L1/L2/L3 accepted at G8 |
| F0010-S0005 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/security-review-report.md | 2026-11-30 |  |
| F0010-S0005 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/deployability-check.md | 2026-11-30 |  |
| F0010-S0005 | Architect | Claude (Sonnet 5.5) / Architect | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/g0-assembly-plan-validation.md | 2026-11-30 |  |
| F0010-S0006 | Quality Engineer | Claude (Sonnet 5.5) / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/test-execution-report.md | 2026-11-30 |  |
| F0010-S0006 | Code Reviewer | Claude (Sonnet 5.5) / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/code-review-report.md | 2026-11-30 | CR-L1/L2/L3 accepted at G8 |
| F0010-S0006 | Security Reviewer | Claude (Sonnet 5.5) / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/security-review-report.md | 2026-11-30 |  |
| F0010-S0006 | DevOps | Claude (Sonnet 5.5) / DevOps | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/deployability-check.md | 2026-11-30 |  |
| F0010-S0006 | Architect | Claude (Sonnet 5.5) / Architect | PASS | planning-mds/operations/evidence/runs/2026-11-30-119eb5ab/g0-assembly-plan-validation.md | 2026-11-30 |  |

| F0010-S0001 | Quality Engineer | Codex / Quality Engineer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0001 | Code Reviewer | Codex / Code Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0001 | Security Reviewer | Codex / Security Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0001 | DevOps | Codex / DevOps | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0001 | Architect | Codex / Architect | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0002 | Quality Engineer | Codex / Quality Engineer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0002 | Code Reviewer | Codex / Code Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0002 | Security Reviewer | Codex / Security Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0002 | DevOps | Codex / DevOps | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0002 | Architect | Codex / Architect | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0003 | Quality Engineer | Codex / Quality Engineer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0003 | Code Reviewer | Codex / Code Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0003 | Security Reviewer | Codex / Security Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0003 | DevOps | Codex / DevOps | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0003 | Architect | Codex / Architect | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0004 | Quality Engineer | Codex / Quality Engineer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0004 | Code Reviewer | Codex / Code Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0004 | Security Reviewer | Codex / Security Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0004 | DevOps | Codex / DevOps | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0004 | Architect | Codex / Architect | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0005 | Quality Engineer | Codex / Quality Engineer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0005 | Code Reviewer | Codex / Code Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0005 | Security Reviewer | Codex / Security Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0005 | DevOps | Codex / DevOps | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0005 | Architect | Codex / Architect | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0006 | Quality Engineer | Codex / Quality Engineer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0006 | Code Reviewer | Codex / Code Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0006 | Security Reviewer | Codex / Security Reviewer | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0006 | DevOps | Codex / DevOps | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Remediation review pending; original signoff retained above |
| F0010-S0006 | Architect | Codex / Architect | PENDING | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Remediation review pending; original signoff retained above |

| F0010-S0001 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0001 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0001 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0001 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0001 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0002 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0002 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0002 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0002 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0002 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0003 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0003 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0003 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0003 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0003 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0004 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0004 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0004 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0004 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0004 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0005 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0005 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0005 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0005 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0005 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0006 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0006 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0006 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0006 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |
| F0010-S0006 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Fresh observed remediation review; operator G4 pending |

| F0010-S0001 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0001 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0001 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0001 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0001 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0002 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0002 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0002 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0002 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0002 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0003 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0003 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0003 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0003 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0003 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0004 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0004 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0004 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0004 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0004 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0005 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0005 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0005 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0005 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0005 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0006 | Quality Engineer | Codex / Quality Engineer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/test-execution-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0006 | Code Reviewer | Codex / Code Reviewer | APPROVED | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/code-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0006 | Security Reviewer | Codex / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/security-review-report.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0006 | DevOps | Codex / DevOps | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/deployability-check.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |
| F0010-S0006 | Architect | Codex / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-07-f3dec3e8/g0-assembly-plan-validation.md | 2026-12-07 | Final signoff after operator G4 approval and ADR-0083 acceptance |

## Deferred Scope / Handoffs

F0018 owns review-to-commit orchestration, tombstones and RLS; F0020 owns new history routes; F0022/F0023 own UI; F0026 owns deletion/restore proof; F0056 owns derived invalidation; F0027 owns merges. See [PRD](PRD.md#scope--boundaries).

## Tracker Sync Checklist

- [x] Story index regenerated after story files were added.
- [x] Story and tracker validators pass before G3.
- [x] Architect removed the KG `coverage_excluded` and bound sources at G4 (run `2026-11-29-010bdb00`).
- [x] Explicit G3 token recorded (`approve-phase-a`).
- [x] Explicit G5 operator approval tokens recorded.

## Remediation — 2026-12-07

Audit `2026-12-07-bd6422fb` found missing actor attribution, incomplete Rule R copying, missing PostgreSQL CI selection and stale proof/docs. Fixes and fresh evidence are in `2026-12-07-f3dec3e8`: C1/C2/H1/H2/H3 and CR-L1/L2/L3 resolved, 2330 tests pass after documented environment retries, 41 F0010 cases pass, no unresolved code/security finding. The operator explicitly approved remediation closeout and ADR-0083 acceptance with “yes i approve”. The archived folder remains at its stable path; the approved remediation supersedes the original completion evidence. No implementation finding or low recommendation remains open.
