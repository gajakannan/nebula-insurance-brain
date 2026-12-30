# F0018-S0004 — Persist refusal reasons and review referrals

**Story ID:** F0018-S0004
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Persist refusal reasons and review referrals
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Dana the Platform Engineer
**I want** a durable reason for each non-applying canonical proposal and an actionable review referral when applicable
**So that** temporal and authority refusals can be investigated without claiming a failed proposal changed truth.

## Context & Background

Requirement sources: F0008 handoff: durable refusal codes; ADR-0078 D8; ADR-0038 no-rule review. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** Each temporal/business refusal reached after authorized proposal resolution persists its machine-readable reason beside the correlated authorization decision/attempt, even when the canonical transaction rolls back. Preserve existing HTTP 422 code semantics and 409 stale/concurrency semantics.

- [ ] **AC2:** No matching source-authority rule and unresolved source-authority conflict create a durable review referral with proposal, policy basis and reason, while leaving fact versions, changes, semantic commits and success outbox events unchanged.

- [ ] **AC3:** Temporal refusals eligible for human adjudication produce a review referral with their original code and basis. Malformed, unauthenticated, missing-resource and authorization-denied requests produce no actionable review task containing protected material; existing authentication and non-disclosing denial responses remain.

- [ ] **AC4:** A repeated identical refused attempt can be correlated without duplicate actionable review items; a different proposal revision is separately attributable. Retry cannot convert a stored refusal into canonical success without re-evaluation under current authority.

- [ ] **AC5:** Review payloads and outcome reads require current access to the complete referenced evidence. Public failure responses do not expose internal grants, hidden resource existence, source excerpts or private policy details.

- [ ] **AC6:** An authorized fresh read distinguishes failed/referral outcomes from accepted/replayed commits. Refusal logging or referral persistence failure cannot report a successful review referral or canonical mutation; failure injection proves zero success effects.

- [ ] **AC7:** Refusal records are append-only, keep actor/time/trace and the selected policy versions when available, and contain no credentials or copied evidence text. Losing concurrency attempts retain their failed audit attribution.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| Existing canonical commit refusal path and internal review referral consumer | Submit a proposal that cannot be applied; inspect its authorized outcome | Only the explicitly authorized operation; history is read-only | Persist correlated non-success audit/reason and eligible review referral; canonical state remains unchanged | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

Attempt identity; actor; tenant/KB; trace; proposal/revision references; machine reason code; operation outcome; policy basis when evaluated; referral identity/status. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0002 durable decision audit; F0008 temporal reasons; F0009 review persistence; F0010 reason policy. Related: S0001–S0003, S0005.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

The Architect specifies reason taxonomy, authorized referral ownership and retry keys. Q2 requires a matching approved source-authority policy before any referred proposal can be accepted; ordinary annotation cannot override the rule. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
