# F0018-S0007 — Retain exact derivation dependencies

**Story ID:** F0018-S0007
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Retain exact derivation dependencies
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Priya the GL Underwriter
**I want** a derived result to retain the exact accepted inputs and rule basis
**So that** its explanation and access restrictions survive later changes to the underlying facts.

## Context & Background

Requirement sources: Master blueprint §88; ADR-0042 decision 4; F0065 lineage carry-in. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** A supplied derivation records exact input fact-version IDs, producing result/commit and rule/release identity. A current slot ID alone cannot replace an exact version, and later changes do not rewrite stored dependency links.

- [ ] **AC2:** References must exist and match the result’s structural tenant/KB ownership and declared kind. Missing, cross-owner, incompatible or cyclic dependencies are rejected before a successful result is committed.

- [ ] **AC3:** Current read authority is required for every evidence/input dependency before accepting or exposing a derived result; one restricted dependency denies the complete result. No implicit declassification or aggregation exception is introduced.

- [ ] **AC4:** Dependency links and their required audit/outbox records commit atomically with the result. Retry creates no second logical derivation link, and failure injection leaves no orphan accepted result or partial dependency set.

- [ ] **AC5:** The commit hook preserves the versioned rule/fact/evidence reference basis needed by F0065 without implementing assessment, a guideline rule editor, or an initiation interaction.

- [ ] **AC6:** No delivered derivation producer is fabricated. Legacy/direct-source results retain their explicit provenance form; unavailable dependency metadata is marked incomplete rather than backfilled with guessed current facts.

- [ ] **AC7:** A synthetic fixture changes an input after a result is recorded and proves the old exact dependency remains. Automatic invalidation/recomputation, learning jobs and Golden Corpus/holdout writes remain zero.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| Internal canonical commit dependency hook for a derived result | Submit an authorized result with explicit derivation references | Only the explicitly authorized operation; history is read-only | Store exact input-version/rule links atomically with the accepted result | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

Derived result identity; exact input version IDs; rule/version or reviewed release; source/evidence dependencies; tenant/KB; producing commit; explicit producer/completeness marker. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0008 exact versions; F0009 lineage; F0011 schemas. Related: S0002, S0005. F0065 owns assessment evaluation and initiation.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

Architect settles the forward-compatible input/result reference contract with F0065; this run does not amend or reapprove F0065. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
