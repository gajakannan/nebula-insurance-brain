# F0018 — Expected commit-boundary examples

Synthetic development examples extending EX-GL-001. These are expected outcomes for the approved planning package, not observed runtime results, legal precedence or frozen evaluation data. The operator confirmed Q1/Q2 in the PRD: separate authorized source attestation and matching approved policy before referred acceptance, with no ordinary-review override. Phase A is approved by operator token `approve-phase-a`; Phase B is approved by operator token `approve-phase-b` (2026-12-27).

## Definitions and ownership

| Concept | Meaning and governing definition | Story / contract boundary |
|---|---|---|
| Source-authority basis | Exact approved field/context-specific source-family rule; [glossary](../../../domain/glossary.md#source-authority-policy) and ADR-0038 | S0001/S0002; Architect binds release/evaluation contract after G3 |
| Review referral | Durable non-acceptance outcome holding an attributable proposal, applicable rule basis and refusal reason for authorized adjudication; ordinary annotation confers no commit permission | S0003/S0004; existing review and durable-decision contracts, new referral contract in Phase B |
| Refusal reason | Persisted machine reason for a reached non-applying business/temporal evaluation, distinct from authorization allow/deny and from an information state | S0004; shipped temporal/change codes and proposed audit extension |
| Semantic result | One accepted commit with exact resulting version IDs and atomic audit/outbox, returned again only under current authority | S0005; accepted ADR-0041/0078 and canonical-commit request/response |
| Projection delivery | Consumer-specific recoverable application of a canonical outbox event; never canonical authority | S0006; ADR-0041 and §109.3; reserved AGE identifiers for F0034 |
| Derivation dependency | Exact accepted input version, rule/release and evidence links for a result; source restrictions remain inherited | S0007; §88, ADR-0042 and F0065 lineage carry-in |
| Lifecycle/tombstone | [Content-free deletion record](../../../domain/glossary.md#deletion-tombstone) with exact target/authority; events retain the four F0010 meanings | S0008; lifecycle-event/v1; F0026 owns full purge/restore |
| Runtime isolation | Current trusted transaction scope and restricted API/worker roles enforce tenant/KB row policies beneath application authorization | S0009; ADR-0042 and SEC-F8-02 |

## EX-COMMIT-001 — Requested versus issued

An EX-GL-001 broker correspondence assertion requests USD 5,000,000 per occurrence; an authenticated issued-package assertion records USD 2,000,000 for the same predicate/qualifiers and business context. An exact applicable approved GL source-authority rule promotes only the issued USD 2,000,000 answer, leaves both assertions intact and records the applied rule and policy version. Higher request confidence changes nothing. S0001 AC2/AC7, S0002 and S0010 AC2; [EX-OWN-001](../../../examples/source-authority-and-information-state.md#ex-own-001--requested-versus-issued-limit).

Boundary: no issued source, no matching rule, or unresolved contradictory rules yields no issued canonical answer and an authorized review referral. A document-kind label alone is insufficient. Q1 requires an explicit authorized operator attestation of the exact source/document version and source family/business context, separately from document kind. Q2 requires a corrected/new matching approved policy before referred acceptance; ordinary review cannot override authority. Existing accepted truth, if present, is not erased by a failed proposal.

## EX-COMMIT-002 — Review is separately authorized

Rosa corrects an extracted limit under her current annotation/evidence grants. The correction retains the original assertion and one effective decision/reservation. A separate actor with explicit commit authority proposes that exact reviewed result; the commit checks current evidence, decision/content and ontology basis before acceptance. S0002/S0003; ADR-0044, ADR-0052 and accepted ADR-0083.

Boundary: Rosa's Reviewer role alone cannot commit; a revoked source, stale revision or mismatched corrected value refuses acceptance. A reviewed missing answer preserves the shipped temporal metadata rather than fabricating a source statement or new range.

## EX-COMMIT-003 — Failure, refusal and replay

A temporal guard refuses a proposal with its shipped machine code. The attempt's durable audit retains that code after rollback; eligible human adjudication creates one actionable referral. Repeating the same failed proposal, even under a new idempotency key, does not create duplicate actionable tasks. S0004.

Boundary: an authentication/authorization denial cannot create a leaking evidence-bearing referral. An outbox/audit write failure cannot leave accepted fact rows. Matching successful retries return the original semantic IDs only after current access checks; a mismatched proposal under the same key is rejected. Two sessions with one expected revision yield one winner and one 409 loser. S0005.

Dropped response: the commit lands but the connection fails before the 201 arrives. The caller resends the same request with the same key and gets 200 with the original IDs. The row counts do not change. Nothing resends it automatically. S0005.

## EX-COMMIT-004 — Interrupted projection delivery

An accepted commit is readable from canonical storage while its outbox event is pending. Kill delivery before applying the effect, restart and converge; repeat the case with failure after applying the effect but before acknowledgement and converge without duplicate logical effects. Each consumer keeps its own durable acknowledgement. S0006.

Boundary: failed delivery does not unaccept the fact, consume another consumer's event or broaden a revoked grant. Reserved AGE identifiers do not claim that F0034's graph implementation already exists.

## EX-COMMIT-005 — Exact derivation basis

A synthetic derived result names exact accepted version V1 and reviewed rule R1. A later V2 does not rewrite that result's stored dependency on V1. Result/links/audit/outbox are atomic, and every input/evidence restriction participates in current authorization. S0007.

Boundary: a cross-tenant input or unreadable dependency refuses the complete result. With no derivation producer, retain explicit direct/legacy provenance and incomplete metadata; create no fictitious assessment, learning run or propagation job. F0065 owns actual assessment and F0056 owns automatic invalidation.

## EX-COMMIT-006 — Lifecycle intent and unavailable content

An authorized operator records a deletion/tombstone for an exact source and its known dependency references. The tombstone keeps identity/authority/reason and no source text. Subsequent protected reads and result replays honor the current restriction. S0008; lifecycle-event/v1 and ADR-0043.

Boundary: a retraction preserves history and is not deletion; a principal-specific revocation does not erase other principals' history; source withdrawal preserves marked evidence and leaves existing reads unchanged, while a new proposal citing the withdrawn version is referred. A recorded deletion request cannot claim downstream purge or backup-restore completion. [EX-OWN-004](../../../examples/source-authority-and-information-state.md#ex-own-004--deletion-survives-a-restore) is the later F0026 qualification, not proof supplied by this draft.

## EX-COMMIT-007 — Actual runtime identities

Under the configured API and worker identities, normal own-tenant/KB operations succeed, cross-tenant/KB queries and writes fail, pooled connections do not inherit a prior scope, and history triggers cannot be disabled by ordinary runtime privileges. The table/policy inventory includes slot qualifiers and parent-owned link tables. S0009.

Boundary: no superuser, table-owner or BYPASSRLS session is accepted as runtime proof. A missing transaction scope or incompatible privilege setup fails closed; migration credentials remain separate. Application authorization still applies in addition to database policies.

## Later reproduction

S0010 requires observed PostgreSQL, F0011 cross-language contract and regression evidence for these expectations. The [assembly plan](feature-assembly-plan.md) names the commands, schemas, proof files and AC coverage; no absent runtime harness is treated as delivered planning evidence.
