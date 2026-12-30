# F0018-S0001 — Release and apply source-authority policy

**Story ID:** F0018-S0001
**Feature:** F0018 — Canonical commit service + action authorization and policy-version audit
**Title:** Release and apply source-authority policy
**Priority:** Critical
**Phase:** MVP
**Status:** Done
**Planning status:** Phase A approved by operator `approve-phase-a` on 2026-12-27. Phase B approved by operator `approve-phase-b` on 2026-12-27; Implemented in feature run `2026-12-28-90eafada`.

## User Story

**As a** Sameer the Domain Steward
**I want** an operator-approved source-authority rule for the exact field and business context
**So that** requested terms never become issued terms through confidence or document recency.

## Context & Background

Requirement sources: ADR-0038 decisions 1–6; master blueprint §§107.1, 117.1. This is an observable backend capability; F0022/F0023 own user-interface delivery. Read [PRD.md](PRD.md) for the controlling scope and recorded operator decisions.

## Acceptance Criteria

- [ ] **AC1:** An approved release retains its exact tenant, domain, stored predicate key, business context, effective interval, ID/version and verified approval attribution. A draft, unknown or unapproved release cannot authorize promotion; changing rules creates a new release rather than rewriting a prior one.

- [ ] **AC2:** For the issued-limit worked case, evaluate the exact applicable approved rule at commit: authenticated issued-package evidence is AUTHORITATIVE, while submission/broker correspondence is REQUESTED_TERMS. Keep both assertions and their original lineage, even when the request has higher confidence.

- [ ] **AC3:** A rule for a different tenant, domain, predicate, business context or interval cannot match. No applicable rule yields a durable review referral with zero canonical effects and no invented issued answer.

- [ ] **AC4:** Two simultaneously applicable rules with contradictory outcomes cannot be silently resolved by iteration order, newest document, highest confidence or endorsement label. Preserve the conflict and route to review. Canonical acceptance requires a corrected/new operator-approved matching policy that resolves the conflict; ordinary review cannot override source authority (Q2).

- [ ] **AC5:** The GL baseline also preserves the ADR-0038 distinction for issuance status/transaction identifiers (no policy-administration observation in v0.1, therefore NOT_PROCESSED) and underwriter judgments (require an authorized decision record, never infer from document text). Unsupported predicates have no implicit default rule.

- [ ] **AC6:** A caller-supplied document label or model output alone cannot establish the authenticated-issued source family. An authorized operator explicitly attests the exact source/document version’s source family and business context, separately from document classification, with tenant/KB, attesting actor and time retained. Only a valid current attestation can establish the positive source-family basis; missing, denied, revoked or mismatched attestations cannot authorize promotion (Q1).

- [ ] **AC7:** Every applied evaluation is correlated with the authorization audit and records the selected source-authority policy ID/version and rule outcome. A release denied by current permission produces no policy change; tokens and source text never enter the audit.

## Interaction Contract

| Surface / Entry Point | User Action | Editable State | Save / Mutation Result | Reload / Persistence Evidence | Roles / Status Constraints |
|---|---|---|---|---|---|
| Trusted operator policy-release and source-attestation operations, then the existing canonical commit entry | Submit an immutable policy release with explicit operator approval; attest source family/context; evaluate a proposal | Only the explicitly authorized operation; history is read-only | Approved rule and separately attributed source-attestation bases are retained; promotion happens only through the canonical commit boundary | Fresh authorized read plus row/event/audit assertions for the ACs | Current explicit grants; no authority inferred from persona, UI, prior approval or principal kind |

Render-only behavior cannot satisfy this story. Invalid, stale, duplicate and denied cases follow the ACs and the PRD role matrix. Any applying mutation needs correlated audit/event evidence; a non-applying outcome cannot masquerade as a successful write. No new screen or browser control is introduced.

## Data Requirements

Tenant; domain; stored major-versioned predicate key; business context; effective interval; policy ID/version; approval actor/time; source-family classification; rule outcome; exact source/document-version attestation with source family/context, ownership, actor and time. Required ownership, exact-reference, type and revision validation applies before accepting a write; unavailable metadata is not fabricated. Phase B supplies physical schemas and contracts.

## Role-Based Visibility

Use the exhaustive [PRD role matrix](PRD.md#role-based-access). TenantMember reads only explicitly entitled resources; Reviewer annotates only explicitly entitled review tasks and has no canonical grant; ServicePrincipal acts only within explicit current scope; extraction workers receive no new commit grant. Trusted operator provisioning is separate and cannot be supplied by request data. Unverified/cross-tenant/KB and external principals gain no access. Every evidence dependency remains subject to current authorization.

## Non-Functional Expectations

Zero unauthorized disclosures or mutations in the scoped negative cases; audit durability and atomicity as specified; at least 80% changed executable-line coverage for delivery. Measure latency in the feature action; no new unmeasured budget. Credentials and source text are excluded from audit/log payloads.

## Dependencies

F0007 predicate identity; F0011 contract delivery; existing ADR-0038 operator decision. Related: S0002, S0004.

## Out of Scope

New UI, business-role grants, source precedence outside the approved GL policy, parsing/model activation, automatic reasoning/learning, full graph/vector projection, production rollout and the F0026 deletion/restore/parity qualification. See PRD for per-owner boundaries.

## Questions & Assumptions

Q1 requires explicit authorized operator attestation separate from classification. Q2 requires a matching approved policy before referred acceptance and allows no ordinary-review authority override. The exact release/approval transport is Architect-owned after G3. The operator resolved Q1/Q2 with “yes to both” on 2026-12-27. That response confirms the two requirements; the complete requirements package subsequently received explicit G3 token `approve-phase-a`. Phase B subsequently received operator token `approve-phase-b` on 2026-12-27; runtime delivery and formal ADR acceptance remain separate. Existing accepted identity/time/change contracts remain controlling.

## Definition of Done

- [ ] Every numbered AC has observed evidence, including denied/error and replay cases.
- [ ] Named entry point produces persisted state and correlated audit/events, or the specified zero-effect refusal.
- [ ] Required regression, conformance and PostgreSQL proofs pass in the feature action.
- [ ] Coverage and required story-level reviewer provenance are recorded in STATUS.md.
- [ ] Documentation and generated story index match the delivered scope.

## Review Provenance

Planning does not supply implementation signoff. Required roles and append-only story signoffs are recorded in [STATUS.md](STATUS.md); Architect finalizes the role matrix in Phase B.
