# F0018-S0010 — Prove compatible canonical commit delivery

**Story ID:** F0018-S0010
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Prove compatible canonical commit delivery
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Dana the Platform Engineer
**I want** reproducible acceptance and compatibility evidence for the commit boundary
**So that** downstream review, temporal reads and assessment work can adopt a measured contract.

## Context & Background

Requirement sources: BLUEPRINT §§0, 2, 3.4.1; F0011 delivery; F0010 receiving obligations. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** Adopt every new/changed payload through the F0011 authored-source, generated offline-bundle and shared Python/Pydantic/AJV conformance pipeline. Inventory exact producers/consumers and prove they agree on accepted/rejected boundary cases.

- [ ] **AC2:** Reproduce the synthetic $5M-request/$2M-issued case through the F0018 commit path and prove both assertions remain, only the authoritative issued answer is promoted, and the exact source-policy version is audited. This is development proof; F0024 owns the real interpretation-to-display integration.

- [ ] **AC3:** Run current-authorization, revoked-source, copied-attestation, review/content-binding, typed money/identifier, information-state and all temporal-kind regression cases through existing protected entry points. No unauthorized payload or mutation is allowed in the scoped negative matrix.

- [ ] **AC4:** Observe atomic rollback, payload-mismatch retry, concurrent winner/loser, outbox crash/redelivery, runtime-role RLS and lifecycle/dependency hook cases on PostgreSQL with explicit before/after row counts and authorized fresh reads.

- [ ] **AC5:** Legacy records keep IDs/history and their explicit incomplete provenance. Unknown authority is not backfilled from current document labels, old rows are not silently promoted, and the migration/rollback/activation procedure identifies incompatible legacy writes for operator reconciliation.

- [ ] **AC6:** All story ACs have observed evidence and required independent signoff in the later feature run, with at least 80% changed executable-line coverage. Measure latency, query and delivery behavior without claiming an unapproved production service-level target.

- [ ] **AC7:** Planning/example fixtures remain synthetic and outside frozen holdout; runtime code, installed schema snapshots and deployed grants change only in the feature action. Phase B may author design schemas and proposed permission contracts. F0018 feature entry requires a fresh plan-review and the F0010 hint/blast receiving checks; no implementation or formal ADR acceptance is claimed by this plan.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| Feature-action development/CI proof and existing API consumers | Execute the approved contract fixtures and PostgreSQL failure/isolation matrix | Only the explicitly authorized operation; history is read-only | Observed evidence for each AC with no generated-contract drift or invented delivered capability | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

AC-to-proof map; F0011 schema/consumer inventory; synthetic examples; migration/role evidence; regression results; changed executable-line coverage. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0011 offline bundle; S0001–S0009. Downstream F0019/F0020/F0022/F0065 are consumers, not delivery prerequisites.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

Phase B selects exact schema/API compatibility rules, fixture files and verification commands. Production latency budgets remain unassigned until measured. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
