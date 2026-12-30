# F0018-S0002 — Enforce current authority at canonical commit

**Story ID:** F0018-S0002
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Enforce current authority at canonical commit
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Priya the GL Underwriter
**I want** every accepted answer to pass current permission, evidence and source-authority checks
**So that** a visible policy or a well-formed extraction cannot bypass restrictions on its facts.

## Context & Background

Requirement sources: ADR-0042, ADR-0050, ADR-0077 D8, ADR-0078; F0018 README carry-ins. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** A verified principal must satisfy current tenant/KB membership, explicit action permission, actual parent, classification, source and resource restrictions conjunctively at commit. A broad entity grant or role allow cannot replace any narrower requirement.

- [ ] **AC2:** Discover and authorize all sources required by the accepted value and returned metadata, including correction ancestry, supporting/ending evidence and copied predecessor attestation. A denied or unavailable required source refuses the whole commit with the existing non-disclosing 404 and zero canonical effects.

- [ ] **AC3:** Re-derive the effective slot restrictions when later evidence arrives. Adding a restricted source cannot leave an earlier broad slot grant sufficient; remainders and relationship/MULTI member versions obey the same evidence-access requirement.

- [ ] **AC4:** Validate the exact submitted assertion revision, predicate/ontology release, typed answer, qualifiers and contract revision against the server-resolved current commit basis. A stale, unknown, incompatible or inadmissible basis is refused or referred to review with a durable reason; do not substitute a newer claim silently.

- [ ] **AC5:** Revalidate current authorization, source-authority applicability and relevant revisions within the mutation boundary before accepting and before returning protected metadata. Revocation or a changed basis between preflight and mutation cannot result in an accepted or disclosing response.

- [ ] **AC6:** Typed assertions satisfying the shipped admission/mood/evidence rules may be proposed; unsupported open statements, missing evidence, confidence scores and package completeness alone confer no canonical authority. Extraction workers receive no new canonical or business-write grant.

- [ ] **AC7:** Successful audit correlates the actor, scope, grant revision, authorization-policy revision, source-authority policy ID/version, source/decision references, semantic commit ID and outcomes. Audit or outbox persistence failure rolls back canonical effects.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| Existing canonical commit API and trusted in-process commit callers | Submit a proposal under a verified acting principal | Only the explicitly authorized operation; history is read-only | One accepted commit or a non-applying outcome; no caller writes canonical tables directly | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

Verified principal; current grant/policy revisions; tenant/KB; slot; expected version; assertion/ontology/contract revisions; complete evidence and attestation references; source-authority rule basis. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0002 current authorization; F0007/F0008 slots/time; F0009 lineage; F0010 reason guards; F0011 validation. Related: S0001, S0003–S0005.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

Q1 requires a valid separately attributed operator source-family/context attestation. Q2 requires a matching approved source-authority rule before acceptance and excludes ordinary-review override. The Architect chooses the authorization envelope and exact internal seam without changing these outcomes. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
