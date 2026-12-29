# F0018-S0006 — Deliver rebuildable projections from the outbox

**Story ID:** F0018-S0006
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Deliver rebuildable projections from the outbox
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Dana the Platform Engineer
**I want** accepted changes to remain readable while interrupted projection delivery recovers
**So that** a worker crash cannot lose truth or duplicate projected effects.

## Context & Background

Requirement sources: Accepted ADR-0041; master blueprint §§88, 109.3; F0034 ownership. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** A successful semantic commit stores a versioned outbox event correlated to its semantic commit, fact versions and tenant/KB. Projection delivery is asynchronous; a failed external projection cannot unaccept committed truth.

- [ ] **AC2:** Terminate a worker after commit before delivery; restart and process the event. The canonical answer remains readable throughout and the final projection effect occurs once for that event/consumer.

- [ ] **AC3:** Terminate delivery after the effect but before acknowledgement; redelivery converges without a duplicate logical effect. Acknowledgement is durable and consumer-specific, so one consumer cannot consume another consumer’s work.

- [ ] **AC4:** Failure/retry state and processed watermark remain inspectable to an authorized operator. A failed consumer cannot mark an event delivered, lose it, or cause a second canonical commit.

- [ ] **AC5:** Outbox events reserve stable source-commit and AGE projection identifiers sufficient for later F0034 adoption. F0018 does not deliver an AGE graph, graph query, vector index, or historical graph traversal.

- [ ] **AC6:** Rebuild/replay starts from authoritative canonical history and event identity rather than treating a projection as truth. Unauthorized reads are denied under current grants even when the projection predates revocation; immediate read-your-write uses canonical storage.

- [ ] **AC7:** Workers use their own bounded current service scope and the S0009 runtime-role protections. Audit and logs identify event/consumer/outcome without copying protected content or credentials.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| Existing outbox producer/projector and canonical fact read | Accept a commit, interrupt delivery, restart and replay | Only the explicitly authorized operation; history is read-only | Durable canonical commit plus independently acknowledged idempotent consumer delivery | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

Event identity; source commit/version; projection target/reserved ID; consumer identity/version; watermark; attempt/failure state; rebuild generation where applicable. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0008 commit/outbox; F0002 worker scope. Related: S0005, S0008. F0033/F0034 remain later projection producers.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

Architect settles event contract/version, consumer acknowledgement semantics, canonical fallback and measured lag reporting. No production latency/lag budget is invented in Phase A. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
