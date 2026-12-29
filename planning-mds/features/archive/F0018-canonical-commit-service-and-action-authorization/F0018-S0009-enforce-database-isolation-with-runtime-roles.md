# F0018-S0009 — Enforce database isolation with runtime roles

**Story ID:** F0018-S0009
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Enforce database isolation with runtime roles
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Ingrid the Persistence Engineer
**I want** runtime connections that cannot bypass history guards or tenant row restrictions
**So that** the application’s ordinary credentials cannot disable the protections it relies on.

## Context & Background

Requirement sources: SEC-F8-02; ADR-0042 decision 3; ADR-0077 D8; ADR-0078 consequences. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** API and worker use explicit runtime identities that are neither superuser, BYPASSRLS nor table owner. Migration/owner credentials are separate and are absent from API/worker runtime configuration in local development and CI.

- [ ] **AC2:** Under each real runtime identity, normal authorized reads/writes succeed while attempts to disable immutability enforcement or rewrite/delete/truncate canonical history are rejected. The proof uses the actual connection roles, not an administrative session posing as a runtime test.

- [ ] **AC3:** The tenant-owned table inventory covers the existing authoritative kernel and F0018 additions, explicitly including fact_slot, fact_slot_qualifier, canonical_fact_version and canonical_fact_change. Each row names ownership basis, policy and proof, or a justified non-tenant/control-table exception.

- [ ] **AC4:** For each inventoried policy, two tenants and two KBs prove own-scope access and zero cross-scope rows/writes under API and worker identities. Link tables inherit verified parent ownership; joins and foreign keys cannot bypass the owner boundary.

- [ ] **AC5:** Missing, invalid or stale transaction scope fails closed. Pool reuse and a worker switching tenants cannot inherit prior transaction authority; client tenant headers or payload fields alone never establish the trusted database context.

- [ ] **AC6:** Identity resolution and current membership/grant lookup still function through a documented bounded bootstrap path without giving runtime roles unrestricted protected-data access. Application authorization remains mandatory in addition to row policies.

- [ ] **AC7:** Migration and deployment preflight report incompatible existing ownership/privileges without silently repairing or fabricating provenance. Upgrade preserves history and prior IDs; unsafe downgrade or a role/policy setup failure refuses runtime startup. Correlatable audit and regression evidence prove the resulting behavior.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| API/worker connections in local and CI runtime configuration | Run normal operations and isolation/immutability proofs as the deployed application/worker identities | Only the explicitly authorized operation; history is read-only | Use bounded runtime privileges and tenant/KB row policies; separate migration privilege | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

Role/privilege inventory; tenant-owned table/policy matrix; verified transaction scope; migration identity; policy coverage and negative-proof evidence. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0002 ownership; F0007 fact_slot/qualifiers; F0008 canonical versions/changes; F0010 immutability; existing database deployment. Related: all commit stories.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

Architect owns the complete existing/new-table inventory, bootstrap exceptions, secure context-setting pattern and migration/rollback sequence; missing inventory entries block Phase B readiness. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
