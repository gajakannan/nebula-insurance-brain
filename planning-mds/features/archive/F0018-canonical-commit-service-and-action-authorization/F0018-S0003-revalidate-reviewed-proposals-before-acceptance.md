# F0018-S0003 — Revalidate reviewed proposals before acceptance

**Story ID:** F0018-S0003
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Revalidate reviewed proposals before acceptance
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Rosa the Business Reviewer
**I want** an evidence adjudication to remain distinct from canonical acceptance
**So that** review corrections preserve accountability without granting the reviewer additional authority.

## Context & Background

Requirement sources: ADR-0044, ADR-0052; F0009 correction lineage; accepted ADR-0083. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** Submitting ACCEPT, CORRECT or REJECT records the review result and applicable correction lineage without automatically writing a fact version. The Reviewer role alone cannot commit canonical truth.

- [ ] **AC2:** The later commit authenticates its own actor and rechecks current action permission, every required evidence source, the assertion revision and ontology basis; a prior reviewer allow is never reused as a commit allow.

- [ ] **AC3:** A proposed corrected/retracted answer must use the shipped ADR-0083 decision action and normalized content binding. Wrong-tenant/KB, unrelated-slot, missing, stale or mismatched decisions are rejected with no canonical effect and retain the existing refusal semantics.

- [ ] **AC4:** A reviewed missing successor preserves the shipped predecessor temporal range, precision, basis and attestation metadata, with current read checks over copied sources. SUPERSEDED retains its PRESENT-to-missing refusal; review does not redefine information states or change reasons.

- [ ] **AC5:** A duplicate effective review decision produces no second corrected assertion or learning-candidate reservation; competing review submissions keep their shipped applied/non-applied attribution. Duplicate canonical acceptance obeys S0005 independently.

- [ ] **AC6:** A source-authority referral retains the original proposal, policy basis and exact review reason. Review annotation alone does not establish that a requested source was issued; a referred proposal may be accepted only after re-evaluation against a matching corrected/new operator-approved policy. No ordinary-review override is allowed (Q2).

- [ ] **AC7:** Reloaded review, assertion, commit and audit records identify the original reviewer separately from the accepting actor and preserve links to the exact reviewed evidence. Failed commit authorization adds no successful commit audit, fact change or outbox event.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| Existing review submission followed by an explicit authorized commit invocation | Adjudicate the evidence; an independently authorized actor proposes canonical acceptance | Only the explicitly authorized operation; history is read-only | Review records its own result; a separate commit reauthorizes and validates the exact decision | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

Review item/batch/decision; verified reviewer; decision action; reviewed assertion revision and corrected value/state/scope; submitting commit principal; current authority and ontology basis. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0002; F0009 effective corrections and learning reservation; F0010 decision/content binding. Related: S0002, S0004, S0005. F0022 owns new UI.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

Q2 is settled: a matching approved policy is required before referred canonical acceptance, with no ordinary-review override. It cannot relax the existing distinction between annotation and canonical commit. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
