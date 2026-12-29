# F0018-S0005 — Commit atomically under retry and concurrency

**Story ID:** F0018-S0005
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Commit atomically under retry and concurrency
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Ingrid the Persistence Engineer
**I want** one durable semantic result under retries, races and interrupted writes
**So that** accepted history remains unambiguous and never loses its audit or delivery event.

## Context & Background

Requirement sources: Accepted ADR-0041, ADR-0077, ADR-0078, ADR-0083; master blueprint §109.2. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** Acceptance commits fact versions, canonical changes, review linkage, semantic commit, required authorization/source-policy audit and outbox in one atomic boundary. Inject failure at each write and prove none of that attempt’s success effects remain.

- [ ] **AC2:** Matching retries return the original semantic commit and resulting version IDs with zero additional canonical changes or duplicate success events. Reusing the key with a different normalized proposal is rejected instead of silently returning or applying a different value.

- [ ] **AC3:** A replay still checks current authority over the original result and all returned sources. Revoked access refuses disclosure; idempotency cannot restore a past grant or replay an automatic mutation after re-authentication.

- [ ] **AC4:** Two independent concurrent proposals with the same expected current revision produce exactly one winner and one 409 stale/conflict refusal. The losing attempt writes no successful commit/change/outbox effects and keeps its failed audit/reason.

- [ ] **AC5:** Retroactive STATE and EVENT changes preserve valid/recorded coordinates, unaffected remainders and exact source payloads. ETERNAL facts and RELATIONSHIP/MULTI member slots follow the shipped kind/reason rules rather than an alternative mutation algorithm.

- [ ] **AC6:** The close-only recorded-upper-bound update remains the only permitted historical-version update. DELETE/TRUNCATE, other version rewrites and cross-slot split lineage are rejected by database constraints/triggers under the actual runtime roles.

- [ ] **AC7:** Source receipt, artifact creation, assertion creation and canonical acceptance remain separate timestamps. A fresh authorized read exposes the committed answer immediately from canonical storage without waiting for a projection; prior recorded coordinates retain the prior answer.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| Existing canonical commit and existing fact reads | Submit, retry or race a proposal and reload its result | Only the explicitly authorized operation; history is read-only | One semantic result per matching idempotent proposal, with all authoritative effects atomic | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

Idempotency identity and normalized proposal basis; expected current version; slot/member; semantic commit ID; version/change IDs; review linkage; four timestamps; outbox and audit. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0007/F0008 shipped identity/time; F0009 review links; F0010 changes; F0011 schema conformance. Related: S0002–S0004, S0006.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

Architect settles replay-key scope, mismatch response and transactional ordering while preserving the existing successful result contract. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
