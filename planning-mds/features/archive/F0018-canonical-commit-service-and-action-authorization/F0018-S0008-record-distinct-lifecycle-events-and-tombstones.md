# F0018-S0008 — Record distinct lifecycle events and tombstones

**Story ID:** F0018-S0008
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Record distinct lifecycle events and tombstones
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Noor the Security Administrator
**I want** revocation and deletion intent to stay distinct from correcting an accepted fact
**So that** operators can enforce unavailability without erasing the meaning of temporal history.

## Context & Background

Requirement sources: ADR-0043 decisions 1–5; accepted ADR-0083 lifecycle vocabulary; F0018 README. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** Record SOURCE_WITHDRAWN, CANONICAL_RETRACTED, ACCESS_REVOKED and AUTHORIZED_DELETION according to the shipped lifecycle-event/v1 meanings and effects. Reject event substitution and unknown payloads before any successful lifecycle effect.

- [ ] **AC2:** Source withdrawal records source eligibility intent without pretending the source content was deleted. Access revocation records the exact affected authority and never retracts another principal’s canonical history.

- [ ] **AC3:** An authorized-deletion tombstone retains target identity, actor/authority, reason, time and dependency/audit references but contains no deleted source content. The record truthfully distinguishes requested/recorded intent from downstream purge completion.

- [ ] **AC4:** Event, tombstone where required, audit and outbox are atomic and idempotent per logical request. Failure injection and retry prove no duplicate logical event or falsely completed deletion.

- [ ] **AC5:** A current revocation or deletion/tombstone restriction prevents subsequent protected reads/commits from exposing the affected material, including a dependent result and an idempotent replay. Old business/recorded dates cannot revive current access.

- [ ] **AC6:** Recording lifecycle intent requires verified explicit operator authority on the target; an ordinary Reviewer/TenantMember grant cannot delete, revoke or override retention. Denied/missing targets retain non-disclosing behavior and zero lifecycle effects.

- [ ] **AC7:** Export the content-free record and dependency hook needed by F0026’s operator deletion and restore reapplication. Full dependency purge, backup restore drill, retention schedules/legal holds and offline-copy recall are not claimed as F0018 completion.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| Trusted authorized operator lifecycle recording operation; existing protected reads | Record withdrawal, revocation or authorized-deletion intent with its exact target | Only the explicitly authorized operation; history is read-only | Persist typed event, audit and applicable content-free tombstone; canonical retraction stays on its existing path | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

Lifecycle-event/v1 type; target identity; ownership; operator/authority; reason/time; correlation; tombstone identity; dependency references and downstream completion state. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0010 shipped lifecycle-event/v1; F0002 scope/audit. Related: S0004–S0007. F0026 owns delete/restore workflow qualification.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

Architect settles trusted operator permission and event/tombstone transport; no new end-user role or automatic retention schedule is implied. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
