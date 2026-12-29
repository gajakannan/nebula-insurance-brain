# F0018 — Canonical commit service + action authorization and policy-version audit

**Feature ID:** F0018
**Feature Name:** Canonical commit service + action authorization and policy-version audit
**Priority:** Critical
**Phase:** MVP — v0.1B
**Status:** Phase A approved by operator `approve-phase-a` (2026-12-27); Phase B approved by operator `approve-phase-b` (2026-12-27); implementation Not Started
**Plan Run:** `2026-12-27-ac7e0cbd` (A+B, new)

## Feature Statement

**As a** knowledge worker relying on accepted insurance facts
**I want** one canonical acceptance boundary with current authorization, evidence, source authority and durable outcomes
**So that** accepted truth is attributable, temporally consistent and recoverable without elevating a document claim or review annotation into authority.

## Business Objective

Goal: complete the canonical commit boundary assigned by master blueprint §§66, 88, 106.3, 107.1 and 109. Baseline: the shipped F0002/F0007–F0011 kernel already authorizes protected consumers, validates typed answers, preserves close-only bitemporal history and records correction/retraction lineage. It lacks the complete source-authority release/evaluation, operator source attestation and referral contract, full commit orchestration, persisted business refusal reasons, complete derivation/lifecycle hooks, and runtime-role/RLS remediation.

Target: all 70 numbered ACs in ten stories are observed in the later feature action; zero unauthorized payloads/mutations in the scoped negative suite; one semantic result per matching retry; no partial accepted state after injected failure; at least 80% changed executable-line coverage. Planning supplies expected behavior, not runtime proof.

## Problem Statement

The existing commit proof is insufficient as the sole enterprise write path while the trusted source-family attestation basis has no implementation, business refusals lose their reason after rollback, and runtime connections can bypass history triggers. Source authority, review authority, extraction confidence and permission to read/commit answer different questions. F0018 must preserve all four distinctions and reuse the accepted slot/time/change contracts.

## Scope & Boundaries

**In Scope — MVP:**

1. Versioned operator-approved SourceAuthorityPolicy releases keyed by tenant, domain, stored predicate, business context and effective interval; per-source AUTHORITATIVE/ADVISORY/REQUESTED_TERMS outcomes and exact applied rule audit. A separate explicit authorized operator attestation binds the exact source/document version to its source family and business context; document classification alone confers no authority.
2. Current actor/action, structural owner, parent/classification/source and complete evidence checks at the sole canonical acceptance boundary; current assertion/ontology/contract basis; restrictions re-derived when evidence changes.
3. Explicit review-to-commit orchestration without treating annotation as approval; consume the shipped corrected/retracted decision/content binding and information-state/time rules.
4. Durable per-refusal business/temporal reasons and authorized review referrals, with zero success effects for denied/refused proposals.
5. Atomic canonical history, review linkage, audit and outbox; idempotency, concurrency, safe result replay and canonical read-your-write.
6. Recoverable idempotent outbox delivery and reserved AGE identifiers; exact derivation input/rule/evidence links for later producers.
7. Distinct lifecycle-event recording and content-free deletion/revocation tombstone hooks, consuming F0010 vocabulary.
8. Actual non-superuser/non-owner application and worker roles, complete tenant-owned row-security inventory/pattern, migration separation and local/CI proofs.
9. Compatible F0011 contract delivery, independent expected examples, PostgreSQL regression/failure/isolation proofs and measured implementation coverage.

**Out of Scope / Future owners:**

- F0017 entity matching/merge behavior; F0019/F0025 endorsement business flow and integrated temporal acceptance.
- F0015/F0016 extraction/profile/run producers; no reparse, model call, automatic decider or new extraction activation.
- F0020 new graph/temporal/history query surfaces; F0022/F0023 review/360 UI, source-policy display and user initiation; F0021 session transport remains the shipped contract.
- F0065 guideline rule authoring/evaluation/assessment initiation. Its plan-review H1–H3 and fact-answer/precision rework remain pending in a separate authorized plan run; this run only defines compatible hooks.
- F0033/F0034 graph/vector implementation; F0041/F0042 learning/promotion; F0056 propagation/recomputation; generalized conflict engine, decision ledger, execution gate or delegated agent writes.
- F0026 full deletion dependency purge, backup-restore reapplication, production isolation qualification, cross-runtime policy parity, retention/legal-hold schedules and production deployment.
- Jurisdiction-specific legal precedence, authenticity scoring, multi-carrier policies, new external broker/MGA access, new end-user roles/grants or administrative UI.

## Personas

Reuse six established personas in [personas.md](personas.md): Priya (underwriter), Rosa (reviewer), Sameer (domain steward), Dana (platform engineer), Ingrid (persistence engineer) and Noor (security administrator). Personas describe needs and confer no security role. The source-policy release approver is the operator under ADR-0038.

## Acceptance Criteria Overview

- [ ] Apply only an exact approved source-authority rule; preserve competing claims and requested-versus-issued meaning (S0001).
- [ ] Reauthorize every accepted/returned dependency and current semantic basis (S0002).
- [ ] Keep review adjudication and canonical acceptance independently attributable (S0003).
- [ ] Retain each reached refusal code and eligible referral durably without success effects (S0004).
- [ ] Prove atomicity, safe replay, one concurrent winner and unchanged accepted temporal rules (S0005).
- [ ] Recover outbox delivery without duplicate logical effects or making projections authoritative (S0006).
- [ ] Retain exact derivation dependencies with inherited access restrictions (S0007).
- [ ] Record distinct lifecycle intent and content-free tombstones without claiming purge completion (S0008).
- [ ] Prove scope isolation and history guards under actual runtime roles (S0009).
- [ ] Reproduce all ACs and compatible contracts in the feature action (S0010).

## UX / Screens

No new or materially changed screen. Existing API/service callers submit an authorized proposal and receive an accepted/replayed result, review referral or non-applying failure. Existing review submission records adjudication; an explicitly authorized commit invocation independently accepts the exact result. Trusted operator operations release source policy and record lifecycle events; the Architect specifies their transport after Phase A approval. New frontend editing/display/initiation belongs to F0022/F0023 and F0065.

Workflow: approved policy + trusted source basis → authorized proposal → evidence/current-revision checks → accepted atomic commit or durable refusal/referral → canonical fresh read → asynchronous delivery. A review referral is a persisted non-acceptance outcome. Rendering or logging alone cannot satisfy its persistence requirement.

## Screen Layouts (ASCII)

No UI — backend commit/policy/lifecycle operations and runtime isolation. Desktop and narrow wireframes do not apply. Existing shell/review layouts are not modified.

## Data Requirements

| Concept | Required meaning |
|---|---|
| Authorization envelope | Verified actor, current memberships/grant revision, tenant/KB, actual resource/parent/classification/source constraints, action/purpose and authorization-policy revision; business time does not restore old access |
| Source-authority rule | Immutable approved ID/version, exact applicability key/interval and source-family outcome; distinct from access policy and extraction confidence |
| Trusted source basis | Attributable classification of source family/business context; document profile/classification alone cannot authenticate an issued package; explicit authorized operator attestation of the exact source/document version and context, with ownership, actor and time (Q1) |
| Proposal/decision basis | Exact assertion, ontology, contract and review revisions; normalized typed value/state/scope, slot qualifiers, expected version and source/evidence closure |
| Commit/result | Semantic commit and version IDs, full valid/recorded metadata, four separate timestamps, reason/decision links, canonical changes |
| Refusal/referral | Attributed attempt, machine reason/outcome, policy basis if known and deduplicated eligible review reference; no protected text in audit |
| Outbox/projection hook | Stable event, source commit/version, consumer and projection identity, durable watermark/failure/rebuild basis |
| Derivation dependency | Exact accepted input versions, rule/release and evidence references; inherited restrictions; no fabricated producer |
| Lifecycle/tombstone | Shipped event type, target owner/identity, explicit authority/reason/time, content-free tombstone and honest downstream completion state |
| Runtime isolation | Actual role privilege and tenant-owned table/policy inventory, secure transaction scope and separate migration identity |

These are semantic requirements. Physical tables, field schemas, paths, new contract versions, transport/status choices and migration sequence belong to Phase B. Existing facts and constraints remain authoritative until an explicitly reviewed compatible change.

## Role-Based Access

| Principal / existing role | Read | Review / propose | Canonical acceptance / administration |
|---|---|---|---|
| TenantMember | Only current explicitly granted content/review/fact resources and every dependency | No annotation/ingestion from this role | No commit, source-policy approval, deletion or revocation grant |
| Reviewer | Only current explicit review/evidence reads; no automatic TenantMember permissions | Existing scoped review_task:annotate; verified reviewer identity | Review alone never commits or approves source policy |
| ServicePrincipal / commit caller | Explicit current read grants over all required sources/results | Propose only within its own explicit action/scope grants | Existing fact_slot:commit where granted; no blanket administration |
| Extraction worker | Existing bounded ingestion/interpretation and evidence scope | Assertions/proposals through allowed engine services | No new canonical/business-write grant; never direct canonical SQL |
| Trusted operator | Explicitly authorized target/policy operations only | Approves each source-authority release; lifecycle operation subject to target authority | Provisioned separately; persona/principal kind is not a grant; exact permission transport is Phase B |
| Unverified, no grant, cross-tenant/KB, external broker/MGA | No new access | No new action | No access introduced |

The source-policy operator is not silently added to Casbin roles. Current restrictions remain conjunctive. Any new resource/action permissions proposed by architecture require explicit review before implementation. Authentication failures retain existing behavior; missing and denied protected resources stay non-disclosing 404. Authorization denial never becomes an information state or a leaking review task.

## Success Criteria

Ten Not Started stories, 70 numbered ACs, expected examples and an AC-to-proof checklist. All require later observed evidence; no story is completed by this plan. PostgreSQL proves atomicity/concurrency/history under actual runtime roles. F0024/F0025 and F0026 retain their separate integration/qualification obligations. Implementation measures latency and projection lag; this PRD does not invent a production latency budget.

## Risks, Open Decisions & Assumptions

**Q1 — trusted source provenance (confirmed 2026-12-27):** the operator answered “yes to both,” selecting explicit authorized operator attestation of source family/business context, separate from F0014 declared document classification. The attestation binds the exact source/document version and tenant/KB, retains actor/time and is revalidated at commit. No document label, profile or model output substitutes for the attestation. The Architect specifies the transport and persistence after G3.

**Q2 — authority referral resolution (confirmed 2026-12-27):** the same “yes to both” response requires a matching corrected/new operator-approved source-authority policy before accepting a referred proposal. Re-evaluate the exact proposal under that policy and current authorization. An ordinary extraction reviewer cannot override missing or conflicting source authority, and no separate authority-override path is introduced in v0.1.

**Existing decisions:** ADR-0038's GL matrix and operator ownership are already recorded; these questions clarify its enforcement, not whether confidence can override it. Accepted ADR-0077/0078/0083 control identity, temporal placement and reasons. Proposed ADR-0038/0042/0043/0052 retain their own cross-feature proof/acceptance gates.

**Architect decisions after G3:** authorization envelope, secure DB scope/bootstrap, complete RLS inventory and role cutover; policy/attestation release contracts and applicability conflicts; exact refusal/referral taxonomy; replay binding; outbox acknowledgements; derivation/lifecycle payloads; migration/legacy compatibility; AC-to-file/proof map. These cannot broaden the approved product outcomes or silently revise a PRD criterion.

**Scope reconciliation:** the reserved README's `Roadmap: Later` is stale; current shard/ROADMAP/BLUEPRINT place F0018 in Now. Update the authored README only; generated tracker regions are compiler-owned. An existing assembly plan does not exist, so there is no prior architecture to overwrite. No canonical/ontology shards are edited during Phase A under this operator contract.

## Dependencies

Direct: archived F0002, F0007, F0008, F0009, F0010 and F0011. Scoped latest-run pointers and their manifests are approved (recorded in this run's artifact-trace.md); detailed runtime revalidation remains a feature-action audit. Existing F0006 admission and F0012/F0013 ontology contracts are transitive carry-ins, not new delivery dependencies. F0014 classification may supply descriptive metadata but does not authenticate source authority; Q1 chooses a separate operator attestation, so F0014 is not added as a direct delivery dependency.

Impacted: F0019/F0020/F0022/F0023/F0024/F0025/F0026/F0034/F0065 and F0069. They consume this boundary and do not become prerequisites for closing F0018's bounded scope. F0065 rework is coordinated by recording the hook contract; no second feature plan is executed implicitly.

## Related Stories

| Story | Outcome | ACs | Implementation |
|---|---|---|---|
| [F0018-S0001](F0018-S0001-release-and-apply-source-authority-policy.md) | Release and apply source-authority policy | 7 | Not Started |
| [F0018-S0002](F0018-S0002-enforce-current-authority-at-canonical-commit.md) | Enforce current authority at canonical commit | 7 | Not Started |
| [F0018-S0003](F0018-S0003-revalidate-reviewed-proposals-before-acceptance.md) | Revalidate reviewed proposals before acceptance | 7 | Not Started |
| [F0018-S0004](F0018-S0004-persist-refusal-reasons-and-review-referrals.md) | Persist refusal reasons and review referrals | 7 | Not Started |
| [F0018-S0005](F0018-S0005-commit-atomically-under-retry-and-concurrency.md) | Commit atomically under retry and concurrency | 7 | Not Started |
| [F0018-S0006](F0018-S0006-deliver-rebuildable-projections-from-outbox.md) | Deliver rebuildable projections from the outbox | 7 | Not Started |
| [F0018-S0007](F0018-S0007-retain-exact-derivation-dependencies.md) | Retain exact derivation dependencies | 7 | Not Started |
| [F0018-S0008](F0018-S0008-record-distinct-lifecycle-events-and-tombstones.md) | Record distinct lifecycle events and tombstones | 7 | Not Started |
| [F0018-S0009](F0018-S0009-enforce-database-isolation-with-runtime-roles.md) | Enforce database isolation with runtime roles | 7 | Not Started |
| [F0018-S0010](F0018-S0010-prove-compatible-canonical-commit-delivery.md) | Prove compatible canonical commit delivery | 7 | Not Started |

## Rollout & Enablement

The operator resolved Q1/Q2; G1/G2 passed and the complete ten-story/70-AC requirements package received explicit G3 token `approve-phase-a` on 2026-12-27. This authorizes Phase B design. Phase B approved by `approve-phase-b` on 2026-12-27; implementation remains a separate feature action. Architecture starts only after that approval. G4 ontology synchronization and green G5 exit checks precede the separate explicit architecture approval. The plan manifest stays draft until the prescribed publisher completes. A fresh independent plan-review precedes F0018 feature entry, as required by the F0010 receiving obligations. No runtime migration, role deployment, production activation or formal ADR acceptance occurs in this planning action.

## Sources

[BLUEPRINT](../../../BLUEPRINT.md) §§0–4.22; [master blueprint](../../../architecture/master-blueprint.md) §§66, 88, 106.3, 107.1, 109, 110, 120.4; dated ownership/carry-in amendments in [README](README.md); [ADR-0038](../../../architecture/decisions/ADR-0038-semantic-authority-and-source-ownership.md), [ADR-0041](../../../architecture/decisions/ADR-0041-atomic-semantic-commit-and-projection-delivery.md), [ADR-0042](../../../architecture/decisions/ADR-0042-resource-and-derivation-authorization.md), [ADR-0043](../../../architecture/decisions/ADR-0043-retention-and-revocation-lifecycle.md), [ADR-0052](../../../architecture/decisions/ADR-0052-delegated-agents-and-review-authority.md), [ADR-0077](../../../architecture/decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md), [ADR-0078](../../../architecture/decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md), [ADR-0083](../../../architecture/decisions/ADR-0083-reason-aware-change-semantics-and-lifecycle-events.md). These are system requirements; no external regulatory or legal claim is made.

## Architecture Traceability (Phase B)

The [assembly plan](feature-assembly-plan.md), [commit design](commit-design.md), [database inventory](database-boundaries.md) and proposed [ADR-0086](../../../architecture/decisions/ADR-0086-authorized-canonical-orchestration-and-runtime-isolation.md) bind all 70 approved ACs to six build steps, exact existing/proposed paths, service/mutation contracts and observed proof obligations. Eight new design schemas and the optional request basis are inventoried in contract-inventory.yaml. Phase B design approved by operator `approve-phase-b` on 2026-12-27; no runtime bundle, migration or role change is made by plan.
