# F0018 — Canonical commit service + action authorization and policy-version audit — Status

**Overall Status:** Draft
**Last Updated:** 2026-12-28
**Planning Run:** `2026-12-28-75fa138e` (second Phase B rework; earlier runs `2026-12-28-1668e166` and `2026-12-27-ac7e0cbd`)
**Phase A:** APPROVED — G1/G2 PASS; operator G3 token `approve-phase-a` on 2026-12-27; ten stories / 70 ACs, Q1/Q2 confirmed.
**Phase B:** APPROVED — operator exact token `approve-phase-b` on 2026-12-27, after green G4 and all seven G5 pre-approval operations. Final graph refresh/publication is recorded by this run’s gate-state.json and manifest; no implementation signoff is implied.
**Phase B rework:** plan-review `2026-12-28-6df3cc9a` returned NOT READY (4 High, 5 Medium, 1 Low). Run `2026-12-28-1668e166` repairs all ten findings; re-approved by operator `approve-phase-b` on 2026-12-28. Requirements and all 70 ACs are unchanged.
**Second Phase B rework:** plan-review `2026-12-28-667ff1ed` returned CONDITIONALLY READY (1 High, 1 Medium). Run `2026-12-28-75fa138e` repairs both: a new immutable request contract version, and same-key resend for uncertain commits. Re-approved by operator `approve-phase-b` on 2026-12-28. A follow-up plan-review and the independent Security design review are still outstanding.
**Implementation:** Not started; requires approved plan and fresh plan-review.

## Story Checklist

| Story | Title | Status |
|---|---|---|
| F0018-S0001 | Release and apply source-authority policy | Not Started |
| F0018-S0002 | Enforce current authority at canonical commit | Not Started |
| F0018-S0003 | Revalidate reviewed proposals before acceptance | Not Started |
| F0018-S0004 | Persist refusal reasons and review referrals | Not Started |
| F0018-S0005 | Commit atomically under retry and concurrency | Not Started |
| F0018-S0006 | Deliver rebuildable projections from the outbox | Not Started |
| F0018-S0007 | Retain exact derivation dependencies | Not Started |
| F0018-S0008 | Record distinct lifecycle events and tombstones | Not Started |
| F0018-S0009 | Enforce database isolation with runtime roles | Not Started |
| F0018-S0010 | Prove compatible canonical commit delivery | Not Started |

## Story × Role Progress

All ten stories: Backend, QA, Code Review, Security, DevOps and Architect Not Started. AI Engineer Not Started: required for S0009 (step 5b, `neuron/` document worker) and N/A for the other nine stories. Frontend implementation N/A. The final required-role matrix is below; no provenance is fabricated by planning.

## Backend Progress

- [ ] Source-policy evaluation, commit orchestration and durable refusal/referral outcomes.
- [ ] Atomic retry/concurrency, outbox and derivation/lifecycle hooks.
- [ ] Runtime roles/RLS migration and safe cutover.
- [ ] Compatible API/schema delivery and PostgreSQL regression proofs.

## AI Engineer Progress

- [ ] S0009: worker CLI, submission and integrity sweep use verified service identity and scoped sessions (`neuron/`, step 5b).
- [ ] S0009: worker-scope tests and existing `neuron/` regressions pass under the real `brain_worker` role.

## Frontend Progress

N/A — no new or materially modified UI. F0022/F0023 own screen delivery.

## Cross-Cutting

- [ ] All 70 ACs have observed evidence; changed executable-line coverage >=80%.
- [ ] Required independent story-level signoffs recorded in the later feature run.

## Required Signoff Roles (Set in Planning)

Architect sets all five roles required for every story because each slice participates in a security-sensitive transactional boundary and runtime deployment. This is a planning requirement, not a signoff. No role has signed off.

| Role | Required | Why Required | Set By | Date |
|---|---|---|---|---|
| Quality Engineer | Yes | Acceptance criteria and regression evidence; framework minimum | Architect | 2026-12-27 |
| Code Reviewer | Yes | Independent implementation review; framework minimum | Architect | 2026-12-27 |
| Security Reviewer | Yes | Source/review/dependency authorization and runtime isolation | Architect | 2026-12-27 |
| DevOps | Yes | Actual-role migration/configuration/startup/rollback | Architect | 2026-12-27 |
| Architect | Yes | Shared transaction, scope, schema and cross-feature boundaries | Architect | 2026-12-27 |

## Story Signoff Provenance

Append-only. No implementation signoff rows exist yet.

| Story | Role | Reviewer | Verdict | Evidence | Date | Notes |
|---|---|---|---|---|---|---|

## Planning Decisions and Follow-ups

- Q1/Q2 resolved by operator “yes to both”: explicit separately attributed source attestation; matching approved policy required before referred acceptance, with no ordinary-review override. See PRD and run gate-decisions.
- G3 operator token `approve-phase-a` received. G5 operator token `approve-phase-b` received on 2026-12-27 after green exit validation; final scripted refresh/publication governs the run status.
- F0065 H1–H3 rework is coordinated but belongs to its own plan run, not this feature's implicit scope.
- Security independently reviews the issuer, guard-function, dispatch and provisioning design before any 0022 code (step 5c). Not yet done.
- Before feature G0: fresh plan-review; Architect runs hint/blast before code edits (F0010 receiving obligations).

## Closeout Summary

Not applicable — no feature implementation or completion approval.

## Tracker Sync Checklist

- [x] Current Now priority and feature path retained; reserved README Later drift corrected. Architect Phase B completed the shard; feature status remains planned.
- [x] STORY-INDEX regenerated for ten draft stories.
- [x] BLUEPRINT feature/story snapshot updated.
- [x] Draft strict story and tracker-only validators pass with zero errors/warnings.
- [x] G1/G2 completed through run-gate.py after validating the clarified requirements.

## Archival Criteria

No archival transition is permitted by planning. All delivered ACs and required independent signoffs must exist in a later approved feature-completion run.
