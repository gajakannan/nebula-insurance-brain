# F0018 — Canonical commit service + action authorization and policy-version audit

**Status:** Planned — Phase A approved; Phase B amended by plan run `2026-12-28-1668e166` after plan-review `2026-12-28-6df3cc9a`, re-approved by operator `approve-phase-b` on 2026-12-28; amended by run `2026-12-28-75fa138e` after plan-review `2026-12-28-667ff1ed`, re-approved by operator `approve-phase-b` on 2026-12-28
**Phase:** v0.1B
**Roadmap:** Now (per the current roadmap; reserved-header drift reconciled 2026-12-27)

## Overview

The canonical commit service is the only write path to truth, with action authorization, source-authority evaluation, policy-version audit, transactional outbox, and projection delivery (sections 66, 107.1, 109).

Source: `planning-mds/architecture/master-blueprint.md` section 95 (epic roadmap) and section 115.3 (sequencing). Governing ADRs: [ADR-0002](../../architecture/decisions/ADR-0002-postgresql-is-the-authoritative-runtime-store.md), [ADR-0028](../../architecture/decisions/ADR-0028-temporal-owns-execution-brain-owns-semantic-state.md), [ADR-0041](../../architecture/decisions/ADR-0041-atomic-semantic-commit-and-projection-delivery.md), [ADR-0050](../../architecture/decisions/ADR-0050-native-policy-evaluation-and-resource-scope.md).

## Requirement-ownership amendment (2026-11-08)

The 2026-11-08 review of the master blueprint against the feature portfolio assigned these requirements to this feature (master blueprint section 106.3). Carry them into the PRD and stories when the feature is planned; the feature status is unchanged.

- **Dependencies:** F0002, F0007, F0008, F0009, F0010, F0011 (previously F0001).
- Own the ADR-0038 SourceAuthorityPolicy - versioned rules keyed by tenant, domain, FactSlot predicate, business context and effective interval; evaluated at commit and recorded in the audit. No applicable rule routes to review. The initial GL policy is operator-approved.
- Phase B settles the ADR-0042 authorization envelope and the PostgreSQL row-security pattern for tenant-owned tables, tested under the real application and worker roles (F0026 proves isolation).
- Carry master blueprint 88 hooks - outbox events reserve AGE projection IDs (F0034 implements) and the commit records derivation dependencies for derived results. Record ADR-0043 deletion and revocation events with tombstones.

## F0008 handoffs (recorded 2026-11-18, remediation run `2026-11-18-bce4909b`)

F0008 closed with two obligations assigned to F0018. Plan them in F0018 Phase A.

1. **SEC-F8-02 — non-superuser application role.** Locally and in CI the API connects as `brain`, a superuser, which can set `session_replication_role = replica` and skip the ADR-0078 D5 immutability triggers. F0018 introduces the application role (with RLS) under which those triggers must hold. Owner: Architect + DevOps. Severity Low, operator-accepted at F0008 G4.
2. **Durable refusal reason codes.** F0008 returns each temporal refusal as a 422 `code` and audits it as a `failed` authorization decision, but the AuthX decision record has no business-reason field. F0018 persists the reason per refusal together with routing refusals to review (ADR-0078 D8 note).

## Shipped contract carry-in: ADR-0077/ADR-0078 (2026-11-21)

F0007 and F0008 shipped [ADR-0077](../../architecture/decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md) (FactSlot identity, `fact-answer/v1`) and [ADR-0078](../../architecture/decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md) (`fact-temporal/v1`, close-only versions). Both are Accepted. The handoffs below come from those records' Consequences sections. Bind Phase B to the as-built contract (master blueprint sections 13 and 14, "As built"), not to the original sketch. The feature status is unchanged.

- RLS for `fact_slot` and `fact_slot_qualifier` is handed here (ADR-0077 D8). `canonical_fact_version` and `canonical_fact_change` are already in the RLS inventory (ADR-0078).
- SourceAuthorityPolicy (ADR-0038) keys on the stored predicate key, and slot restrictions are re-derived when later evidence arrives (ADR-0077 consequences).
- The F0008 handoffs above (SEC-F8-02 application role; durable refusal reason codes) remain.

## Documents

- [PRD.md](PRD.md) — finalized Phase A requirements; Q1/Q2 confirmed; Phase A approved with `approve-phase-a`, Phase B with `approve-phase-b`.
- [personas.md](personas.md) — six reused personas, no new grants.
- [acceptance-criteria-checklist.md](acceptance-criteria-checklist.md) — all 70 ACs and later proof obligations.
- [STATUS.md](STATUS.md) — all ten stories Not Started; planning state and required roles, no implementation signoffs.
- [GETTING-STARTED.md](GETTING-STARTED.md) — context, carry-ins and same-run resume.

Q1 requires separate explicit authorized operator source attestation; Q2 requires a matching approved policy before referred acceptance, without ordinary-review override. The Phase B design is in [feature-assembly-plan.md](feature-assembly-plan.md), [commit-design.md](commit-design.md), [database-boundaries.md](database-boundaries.md) and [contract-inventory.yaml](contract-inventory.yaml). The dated amendments above remain governing inputs.

## Stories

| ID | Title | ACs | Status |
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

**Total Stories:** 10 (70 ACs; all Not Started)

## Docling-Graph scope amendment (2026-09-15) — withdrawn 2026-11-08

> **Withdrawn 2026-11-08.** The operator Rejected [ADR-0060](../../architecture/decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md). Requirements below that are specific to Docling-Graph (templates, compiled Graph configuration, run-owned extraction graphs, upstream chunk/item provenance, Graph quality gates) no longer apply. Pipeline-neutral requirements (checkpoint before model, zero-reconversion reuse, honest evidence precision, idempotent authorized commit, isolation from canonical tables) still apply to the direct-baseline pipeline. The text is kept as history.

[ADR-0060](../../architecture/decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md) governed this planned work until the operator Rejected it on 2026-11-08; see the withdrawal note above.

- Exercise duplicate upstream outputs and activity/job retries through canonical commit idempotency. Extraction graph writes, local deduplication, and upstream schema validation cannot bypass review, authorization, or bitemporal integrity.

## F0010 receiving obligations (2026-12-07 remediation)

Before F0018's feature action, PM runs a fresh plan-review of its approved plan; Architect runs `hint.py` and `blast.py` before the first code edit. These correct the F0010 process deviations recorded in original closeout `2026-11-30-119eb5ab`. Owner: PM + Architect; gate: F0018 G0.

Consume the shipped reason policy and decision-action/content binding, including copied full temporal metadata for reviewed missing answers; do not redefine the change/lifecycle vocabulary. History actor attribution comes from durable original commit audit metadata. `brain_contracts.lifecycle.validate_event` validates lifecycle payloads above the domain; `brain_domain.lifecycle` holds pure vocabulary only.

The original low recommendations CR-L1 (unused retraction source access), CR-L2 (unbounded review-decision scan) and CR-L3 (reverse schema dependency) are addressed in F0010 remediation `2026-12-07-f3dec3e8`; the operator approved that remediation and accepted ADR-0083 on 2026-12-07. They are not additional F0018 implementation scope. Review-to-commit orchestration, source authority, RLS, event recording and tombstones remain F0018 scope.

## Phase B architecture (approved design)

- [Assembly plan](feature-assembly-plan.md) — six build steps, exact file/AC/mutation proof mapping.
- [Commit design](commit-design.md) — policy/attestation, current authorization, retry/referral, delivery and lifecycle flows.
- [Database boundaries](database-boundaries.md) — exhaustive existing/new-table inventory, roles, scope tickets, bootstrap and cutover.
- [Contract inventory](contract-inventory.yaml) and [synthetic structural cases](contract-examples.json).

```mermaid
flowchart LR
  API[Existing API / explicit service caller] --> AUTH[Current authorization facade]
  OP[Verified operator] --> POL[Policy and source attestation]
  AUTH --> CO[Commit coordinator]
  POL --> CO
  CO --> TEMP[Existing temporal placement]
  CO --> DEP[Exact dependencies / lifecycle hooks]
  TEMP --> DB[(PostgreSQL transaction)]
  DEP --> DB
  DB --> OUT[Outbox delivery / receiver receipt]
```

```mermaid
erDiagram
  SOURCE_AUTHORITY_RELEASE ||--o{ COMMIT_SOURCE_BASIS : governs
  SOURCE_ATTESTATION }o--o{ COMMIT_SOURCE_BASIS : supports
  COMMIT_ATTEMPT ||--|{ COMMIT_ATTEMPT_EVENT : records
  COMMIT_ATTEMPT_EVENT }o--o| CANONICAL_COMMIT : accepts
  CANONICAL_COMMIT ||--o{ OUTBOX_EVENT : publishes
  OUTBOX_EVENT ||--o{ OUTBOX_DELIVERY : delivers
  OUTBOX_DELIVERY ||--o| PROJECTION_RECEIPT : acknowledges
  CANONICAL_COMMIT ||--o{ DERIVATION_RECORD : anchors
  DERIVATION_RECORD ||--|{ DERIVATION_INPUT : uses
  LIFECYCLE_RECORD ||--o{ SOURCE_TOMBSTONE : restricts
```

```text
policy + attested document version -> commit source basis
attempt -> append-only outcome -> canonical commit -> event -> delivery/receipt
                                 -> exact derivation input versions
lifecycle record -> content-free tombstone -> current access restriction
```

These are proposed logical relationships, not deployed tables. Existing C4 context/container topology is retained; the component diagram adds in-process boundaries only.
