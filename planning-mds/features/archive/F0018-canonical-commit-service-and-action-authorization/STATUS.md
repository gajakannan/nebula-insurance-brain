# F0018 — Canonical commit service + action authorization and policy-version audit — Status

**Overall Status:** Done / Archived 2026-12-29 — feature run `2026-12-28-90eafada` (clean; G0–G8; operator G4 `approve` 2026-12-29)
**Last Updated:** 2026-12-29
**Planning Run:** `2026-12-28-75fa138e` (second Phase B rework; earlier runs `2026-12-28-1668e166` and `2026-12-27-ac7e0cbd`)
**Phase A:** APPROVED — G1/G2 PASS; operator G3 token `approve-phase-a` on 2026-12-27; ten stories / 70 ACs, Q1/Q2 confirmed.
**Phase B:** APPROVED — operator exact token `approve-phase-b` on 2026-12-27, after green G4 and all seven G5 pre-approval operations. Final graph refresh/publication is recorded by this run’s gate-state.json and manifest; no implementation signoff is implied.
**Phase B rework:** plan-review `2026-12-28-6df3cc9a` returned NOT READY (4 High, 5 Medium, 1 Low). Run `2026-12-28-1668e166` repairs all ten findings; re-approved by operator `approve-phase-b` on 2026-12-28. Requirements and all 70 ACs are unchanged.
**Second Phase B rework:** plan-review `2026-12-28-667ff1ed` returned CONDITIONALLY READY (1 High, 1 Medium). Run `2026-12-28-75fa138e` repairs both: a new immutable request contract version, and same-key resend for uncertain commits. Re-approved by operator `approve-phase-b` on 2026-12-28. The follow-up plan-review `2026-12-28-0a3132af` is done. The independent Security design review first failed the isolation design, then passed the amended one (SD-20 to SD-26) on conditions for the finished 0022.
**Implementation:** Built in the working tree on base `e85b165` (uncommitted at closeout); reconciliations R21–R57 are in the assembly plan.

## Story Checklist

| Story | Title | Status |
|---|---|---|
| F0018-S0001 | Release and apply source-authority policy | Done |
| F0018-S0002 | Enforce current authority at canonical commit | Done |
| F0018-S0003 | Revalidate reviewed proposals before acceptance | Done |
| F0018-S0004 | Persist refusal reasons and review referrals | Done |
| F0018-S0005 | Commit atomically under retry and concurrency | Done |
| F0018-S0006 | Deliver rebuildable projections from the outbox | Done |
| F0018-S0007 | Retain exact derivation dependencies | Done |
| F0018-S0008 | Record distinct lifecycle events and tombstones | Done |
| F0018-S0009 | Enforce database isolation with runtime roles | Done |
| F0018-S0010 | Prove compatible canonical commit delivery | Done |

## Story × Role Progress

Feature run `2026-12-28-90eafada`. Implementation cells reflect built slices with passing proofs on the uncommitted working tree. Code Review and Security passed at G3 with recommendations. Frontend is the regenerated contract delivery only.

| Story | Backend | Frontend | AI | QA | DevOps | Code Review | Security | Overall |
|---|---|---|---|---|---|---|---|---|
| F0018-S0001 | done | not-in-scope | not-in-scope | done | done | done | done | done |
| F0018-S0002 | done | not-in-scope | not-in-scope | done | done | done | done | done |
| F0018-S0003 | done | not-in-scope | not-in-scope | done | done | done | done | done |
| F0018-S0004 | done | not-in-scope | not-in-scope | done | done | done | done | done |
| F0018-S0005 | done | not-in-scope | not-in-scope | done | done | done | done | done |
| F0018-S0006 | done | not-in-scope | not-in-scope | done | done | done | done | done |
| F0018-S0007 | done | not-in-scope | not-in-scope | done | done | done | done | done |
| F0018-S0008 | done | not-in-scope | not-in-scope | done | done | done | done | done |
| F0018-S0009 | done | not-in-scope | done | done | done | done | done | done |
| F0018-S0010 | done | done | not-in-scope | done | done | done | done | done |

## Backend Progress

- [x] Source-policy evaluation, commit orchestration and durable refusal/referral outcomes.
- [x] Atomic retry/concurrency, outbox and derivation/lifecycle hooks.
- [x] Runtime roles/RLS migration and safe cutover.
- [x] Compatible API/schema delivery and PostgreSQL regression proofs.

## AI Engineer Progress

- [x] S0009: worker CLI, submission and integrity sweep use verified service identity and scoped sessions (`neuron/`, step 5b).
- [x] S0009: worker-scope tests and existing `neuron/` regressions pass under the real `brain_worker` role.

## Frontend Progress

N/A — no new or materially modified UI. F0022/F0023 own screen delivery.

## Cross-Cutting

- [x] All 70 ACs have observed evidence on the final code, after G3 found S0001 AC2, S0002 AC4, S0008 AC5 and S0010 AC2 unmet and they were fixed; S0007 is proved with a synthetic rule only; changed executable-line coverage >=80%.
- [x] Required story-level signoffs recorded in feature run `2026-12-28-90eafada`.

## Required Role Matrix

Architect sets all five roles required for every story because each slice participates in a security-sensitive transactional boundary and runtime deployment. This is a planning requirement; the signoffs are in the next section.

| Role | Required | Why Required | Set By | Date |
|---|---|---|---|---|
| Quality Engineer | Yes | Acceptance criteria and regression evidence; framework minimum | Architect | 2026-12-27 |
| Code Reviewer | Yes | Independent implementation review; framework minimum | Architect | 2026-12-27 |
| Security Reviewer | Yes | Source/review/dependency authorization and runtime isolation | Architect | 2026-12-27 |
| DevOps | Yes | Actual-role migration/configuration/startup/rollback | Architect | 2026-12-27 |
| Architect | Yes | Shared transaction, scope, schema and cross-feature boundaries | Architect | 2026-12-27 |

## Story Signoff Provenance

Append-only.

| Story | Role | Reviewer | Verdict | Evidence | Date | Notes |
|---|---|---|---|---|---|---|
| F0018-S0001 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0001 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0001 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0001 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0001 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0002 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0002 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0002 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0002 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0002 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0003 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0003 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0003 | Security Reviewer | Claude / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0003 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0003 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0004 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0004 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0004 | Security Reviewer | Claude / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0004 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0004 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0005 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0005 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0005 | Security Reviewer | Claude / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0005 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0005 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0006 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0006 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0006 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0006 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0006 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0007 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0007 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0007 | Security Reviewer | Claude / Security Reviewer | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0007 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0007 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0008 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0008 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0008 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0008 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0008 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0009 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0009 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0009 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0009 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0009 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0010 | Quality Engineer | Claude / Quality Engineer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/test-execution-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0010 | Code Reviewer | Claude / Code Reviewer | APPROVED WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/code-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0010 | Security Reviewer | Claude / Security Reviewer | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/security-review-report.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0010 | DevOps | Claude / DevOps | PASS WITH RECOMMENDATIONS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/deployability-check.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |
| F0018-S0010 | Architect | Claude / Architect | PASS | planning-mds/operations/evidence/runs/2026-12-28-90eafada/g0-assembly-plan-validation.md | 2026-12-29 | feature run 2026-12-28-90eafada; G4 approved |

## Planning Decisions and Follow-ups

- Q1/Q2 resolved by operator “yes to both”: explicit separately attributed source attestation; matching approved policy required before referred acceptance, with no ordinary-review override. See PRD and run gate-decisions.
- G3 operator token `approve-phase-a` received. G5 operator token `approve-phase-b` received on 2026-12-27 after green exit validation; final scripted refresh/publication governs the run status.
- F0065 H1–H3 rework is coordinated but belongs to its own plan run, not this feature's implicit scope.
- Security reviewed the issuer, guard-function, dispatch and provisioning design before any 0022 code (step 5c): run `2026-12-28-90eafada`, `artifacts/security-design-re-review.md`. It passed the finished 0022 at G3 for exact file hashes and under five conditions (`security-review-report.md`).
- The isolation design changed after the operator's `approve-phase-b` (SD-20 to SD-26, R43, R45, R46, R53, R57). The operator approved it at G4 on 2026-12-29.
- Not possible yet: an extracted assertion supports no fact until its field name is mapped to a predicate key (F0024), one with qualifiers supports none, and no derived result is accepted until F0065 registers a rule (R47, R54, R55).
- Before feature G0: fresh plan-review; Architect runs hint/blast before code edits (F0010 receiving obligations).

## Closeout Summary

- Implemented 2026-12-28/29 in feature run `2026-12-28-90eafada` on base `e85b165`; archived 2026-12-29. No commit was made by the run.
- Tests on the final code: engine 2820 passed, and 3 docker-calling restore tests passed on the host; neuron 317 passed, 35 skipped (6 of them pass on the host); browser 28 passed; 0 contract mismatches; changed-line coverage 95.8%.
- Defects found and fixed in the run: a fact could contradict the source it cites, along several routes (R47, R54, R56); a deletion could be overtaken by a commit (R56); audit times could be backdated without a trace (R57).
- Migrations 0021 and 0022 ran only on isolated databases. Applying them to a shared database is a separate decision.
- ADR-0086 was accepted by the operator on 2026-12-29, after closeout.

## Deferred Non-Blocking Follow-ups

| Follow-up | Severity | Owner | Target |
|---|---|---|---|
| CR-F18-09 correct the 70-criteria claim in STATUS and the G2 reports | low | Quality Engineer | resolved in this run |
| SEC-F18-03 bind artifact ID reservations to their owner | low | Architect | F0026 |
| SEC-F18-04 tie event types to the locked action | low | Architect | before a consumer acts on operator events |
| SEC-F18-06 raise pypdf to 7.2.0 or later | low | AI Engineer | DEP-F18-01 |
| SEC-F18-07 raise the packages that are not reachable | low | AI Engineer and Frontend Developer | DEP-F18-01, DEP-F18-02 |
| SEC-F18-08 bind the local database port to 127.0.0.1 | low | DevOps | next Compose change |
| QE-F18-01 CLI-level cases for the package and enqueue-refusal branches of `worker_cli` | low | Quality Engineer | next worker CLI change (continues QE-F14-01) |
| API-F18-01 one request reaches one knowledge base; a mixed review batch ends in 404 | low | Backend Developer | F0022 review screens |
| OPS-F18-02 agree a latency target for commits (p95 about 150 ms and 104 statements on a development host) | low | Architect | F0026 qualification |
| OPS-F18-01 a worker scope carries no delegation, so a delegated document job would be denied; no shipped submitter creates one | medium | Architect | the first feature that submits delegated jobs |
| DEP-F18-01 raise pypdf to >=7.2.0 (CVE-2026-150312, memory use from a crafted cmap; reachable in the resource-limited converter process) and litellm, transformers, pillow when fixed (not reachable) | medium | AI Engineer | dependency change before the next conversion feature |
| DEP-F18-02 raise parse5 and semver in `experience/` (development and test tools only; not in the shipped bundle) | low | Frontend Developer | next `experience/` change |
| SEC-F18-09 add a member of another knowledge base to the DAST probe | informational | Security Reviewer | F0026 |
| SEC-F18-10 consider revoking large-object functions from `PUBLIC` | informational | Architect | next migration that touches roles |
| SEC-F18-13 mark session events with `database_time` too | informational | Architect | next migration; the reader rule is in GETTING-STARTED |
| Map extracted field names to predicate keys, so that an extracted value can support a fact | n/a (scope) | Product Manager | F0024 |
| Register the first derivation rule, with its own Security review | n/a (scope) | Architect | F0065 |
| Apply 0021 and 0022 to a shared database | n/a (decision) | Operator, DevOps | separate decision, under Security's five conditions |
| Human review of the code | n/a (process) | Operator | advisable before merge: all reviewers were agents of one model family |

## Tracker Sync Checklist

- [x] Feature shard, registry and roadmap set to Archived / Completed at closeout.
- [x] STORY-INDEX regenerated for ten draft stories.
- [x] BLUEPRINT feature/story snapshot updated.
- [x] Draft strict story and tracker-only validators pass with zero errors/warnings.
- [x] G1/G2 completed through run-gate.py after validating the clarified requirements.

## Archival Criteria

Met 2026-12-29: all acceptance criteria and required signoffs exist in the approved feature-completion run `2026-12-28-90eafada`.
