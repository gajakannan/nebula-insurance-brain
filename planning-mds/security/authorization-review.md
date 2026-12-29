# Authorization Review — Nebula Insurance Brain

Status: Baseline (F0002 bounded scope implemented; F0018, F0021, F0022 and F0026 extend it)
**Date:** 2026-09-05; status normalized 2026-11-08 for the strict security audit (SEC-02)
**Owner:** Security role. F0002 part complete; F0018 design inputs recorded 2026-12-28, independent Security review outstanding ([section](#f0018-commit-operator-and-runtime-isolation-design-2026-12-28))

## Scope

This review seeds the Brain's authorization model from the master blueprint (sections 65, 66, 110, and 118 to 122). F0002 delivered the Casbin model and policy files under `policies/`, the verified principal and scope kernel, and its AuthX cases (EX-AUTHX-001–018). The remaining section 121.2 carryover cases are owned by F0018, F0021, F0022 and F0026; this review is updated as each lands.

## Identity and principals

- Identity provider: authentik OIDC. Verified `(issuer, subject)` maps to a stable internal principal through a governed registry contract (proposed ADR-0049).
- Principal kinds: UserPrincipal, ServicePrincipal, AgentPrincipal; Membership, Role, Permission, ResourceScope are first-class (section 66).
- Reviewer identity: the reviewer is the authenticated session principal in the native Review Panel, so there is no callback to trust and no second directory to map (ADR-0057); annotation permission remains separate from adjudication and canonical approval authority (sections 75, 111.2, 125; proposed ADR-0044 and ADR-0052).

## Policy evaluation

- Native Casbin adapter behind an AuthorizationService; typed, server-hydrated resource attributes; cross-runtime behavior fixtures to prove parity with the CRM reference (proposed ADR-0050).
- Decision = current tenant and knowledge-base membership AND permitted action AND actual resource or parent scope AND classification and source restrictions AND delegation limits (section 66).
- Structural tenancy (`tenant_id`, `knowledge_base_id`) is resolved from verified identity and trusted grants, separately from broker, distribution, account, policy, and evidence scope; request filters may only narrow (section 65, ADR-0030).

## Enforcement points

API, commit services, search, vector retrieval, AGE traversal, evidence access, ontology access, conversation context assembly, MCP, and the execution gate. Security filters participate during retrieval, never after (section 66). Historical business query dates cannot reinstate revoked permissions (proposed ADR-0053).

## CRM gaps that must not be copied (section 119)

1. Unverified identity selecting Neuron-owned records (high).
2. Document parent attributes not enforced by the Casbin adapter (high).
3. Token storage and logout not forming one contract (high design inconsistency); the Brain proposes a same-origin BFF with server-held tokens (proposed ADR-0051).
4. Policy parity drift between catalog, matrix, and runtime (medium); the Brain tests all three together.

## Audit

Every authorization decision records policy version or hash, grant revision, actor and delegate, resource and action, decision and reason codes, and trace ID. Baseline enforcement and audit are v0.1 obligations (sections 66, 89).

## Required evidence before acceptance

- Carryover test matrix from section 121.2 implemented and passing for the affected boundaries.
- Isolation, revocation, graph, vector, export, and chat leakage suite passing (section 115.2 Authorization gate).
- Permission catalog and review boundaries documented per section 120.2, with policy files under `policies/`.

## F0018 commit, operator and runtime-isolation design (2026-12-28)

**Status:** Threat-model inputs and required proofs only, written with the Phase B rework (plan run `2026-12-28-1668e166`). **This is not a Security review or signoff.** An independent Security reviewer must record PASS on the four boundaries below before any migration 0022 code is written (F0018 step 5c). Design: [commit design](../features/archive/F0018-canonical-commit-service-and-action-authorization/commit-design.md), [database boundaries](../features/archive/F0018-canonical-commit-service-and-action-authorization/database-boundaries.md), Proposed [ADR-0086](../architecture/decisions/ADR-0086-authorized-canonical-orchestration-and-runtime-isolation.md).

**New trust boundaries:** (1) the scope-ticket issuer pools, one login per process: API, worker, operator CLI and ontology CLI; (2) `SECURITY DEFINER` guard functions, including cross-tenant dispatch; (3) the operator CLI and its capability registry; (4) the offline provisioning tool. The commit service's `execute_canonical_commit` ceiling narrows the existing grant and never replaces it.

| STRIDE concern | Concrete risk / required control | Required proof and owner |
|---|---|---|
| Spoofing | A process names another principal, or a stolen worker setting is enough to act; identity comes only from a verified token, and `BRAIN_WORKER_PRINCIPAL_ID` is a cross-check. The database cannot check the token, so whoever holds an issuer login can name every principal that login allows: any principal for the API issuer, which is trusted; only offline-bound principals for the worker and ontology issuers; only holders of a current capability for the operator issuer | Forged, expired and mismatched worker identity refuse startup or ticket; the worker issuer cannot name another principal, target `brain_app` or call a session function; Backend + AI Engineer, S0009 |
| Tampering | A client-set database value selects a tenant, or a function's search path is hijacked; policies read guard-owned context only, functions use a fixed `search_path` ending in `pg_temp` and qualified names, no runtime role may create temporary tables, and pools reset connections | Set-variable attack, ticket replay, wrong backend/transaction/role and pooled reuse all fail; Backend + Security, S0009 |
| Repudiation | A policy activation or capability grant cannot be traced; append-only events with actor and approval reference. The provisioning operator is asserted, not verified | Every operator command and grant has one event; Backend, S0001/S0008. Residual risk below |
| Information disclosure | Dispatch, queue depth, basis or referral reveals another tenant's data; dispatch returns one KB for the caller's own memberships, depth returns one integer, the basis returns identifiers only after full authorization, and a referral needs READ on every cited source | Two-tenant negative tests on each; Security + QE, S0002/S0004/S0009 |
| Denial of service | A busy tenant starves others, or row security weakens the queue limit; fair rotation and a host-wide count | Two-tenant progress and full-queue tests; AI Engineer + QE, S0009 |
| Elevation of privilege | An operator action, review decision or extraction worker gains commit authority; one capability per command, no self-grant path at runtime, no canonical write privilege for `brain_worker`, no authority from a review decision | Wrong-command, expired and revoked capability; reviewer-only and worker commit refusals; Security + QE, S0001/S0003/S0009 |

**Questions for the Security reviewer**

1. Is it acceptable in v0.1 that one credential holder can both provision a capability and use it? The design records this and does not prevent it.
2. Is an asserted provisioning operator enough, given that the tool depends on OS and credential access, as delegation provisioning already does?
3. Is the issuer credential living in the same process as the document worker acceptable? The conversion child gets no credentials (T-12). A compromise of the worker process itself could request tickets, as `brain_worker` only and for the bound worker principal only, in every KB in which that principal is a member. With one shared issuer login it could have named any principal in any tenant; the review found this (SD-01) and the design changed.

**Answers** (independent design review, feature run `2026-12-28-90eafada`, `artifacts/security-design-review.md`): 1 and 2 are accepted for v0.1 as recorded residual risks with conditions; two-person control and named logins are required before production (F0026). 3 was not accepted as designed and depends on the re-review of the amended design.

## Governed retrieval carry-in (2026-11-06)

**Status:** Requirements and threat-model inputs only; no security acceptance or runtime proof. Applies to F0033–F0036, F0067 replay and conditional F0068 under Proposed [ADR-0076](../architecture/decisions/ADR-0076-governed-graph-assisted-evidence-retrieval.md). Security owns D9 concrete cache-key, invalidation and replay authorization rules in F0035 Phase B. [Design](../architecture/governed-evidence-retrieval-design.md); [EX-RET-002/004/006](../examples/governed-evidence-retrieval.md); handoff §8.

Assets include immutable evidence, source/canonical bindings, typed paths, scores/counts, versioned retrieval and numerical artifacts, caches and traces. Actors are verified knowledge workers, reviewers, bounded service/agent principals and adversarial callers. Trust boundaries run from caller filters to engine-resolved scope/current authority, from canonical/content stores to derived projections, from retrieval to model context, and from recorded traces/caches to replay consumers. Client filters narrow scope; server-resolved basis fields never create grants.

| STRIDE concern | Concrete risk / required control | Required proof owner |
|---|---|---|
| Spoofing | Caller forges principal, root or authorization-basis reference; resolve identity/current grants server side using existing AuthX | Backend + Security, F0035 |
| Tampering | Mixed artifact generations or altered node maps/weights change scores; checksums, coherent input versions and atomic publication; derived records cannot write canonical state | Architect + Backend, F0033/F0034; AI Engineer, F0068 |
| Repudiation | Selection is falsely reported as answer use, or replay omits effective fallback; record basis/actual versions, completeness and grounded answer attribution | Backend + QE, F0035/F0036 |
| Information disclosure | Restricted intermediaries, future topology, spectral bases, counts, caches or timing influence output; constrain the complete eligible domain before scoring/logging and require exact compatibility | Security + QE, RET-35-03 and RET-68-02 |
| Denial of service | Unbounded traversal or numerical work exhausts resources; cap hops, candidates, fan-out, edge types, time and per-tenant cost; no normal-path global per-query decomposition | Backend + AI Engineer, F0035/F0068 |
| Elevation of privilege | Broader grants widen a requested root, stale decisions revive access, or different grant slices are combined; root narrowing, conjunctive dependency checks, final reauthorization and current-authority replay | Backend + Security, F0035/F0036/F0067 |

Authorize seeds, intermediate vertices, edges and evidence dependencies before they affect ranks, visible counts/facets or logs. Endpoint visibility alone does not authorize a relationship. Reuse the execution facade and source/dependency restrictions; do not assemble authority from unrelated grant slices. Missing or incompatible backends can use compatible authorized lexical/hybrid retrieval, otherwise a gap. Current-only topology cannot answer a historical request.

For F0068, matching tenant IDs or filtering final rows is insufficient: the complete influence domain, root, requested scope, mode, snapshot, valid/known coordinates and precision, ontology/content/model/edge profile and authorization revisions must match. Never slice a restricted global eigenbasis and claim isolation. Any relaxation needs a reviewed equivalence/non-influence proof. Projection manifests record build authority but grant no access. Read caches, artifacts and replay under current grants/restrictions; rollback is subject to the same compatibility checks.

Sanitized non-blocking traces contain operation facts and authorized references, not source excerpts, model chain-of-thought or public internal fingerprints/topology summaries. Enforce existing retention/deletion policy on source-bearing derivatives. Trace failure marks incompleteness; it does not manufacture evidence or fail an otherwise authorized answer. F0067 remains read-only and follows answer access.

Acceptance requires non-influence, tenant/root isolation, revocation, historical and source/canonical proofs, negative counts/facets/log/cache/replay tests and assessment of timing channels. With admissible inputs unchanged, mutate/revoke an unauthorized node/edge and compare returned IDs, paths, scores, selected context and visible counts. Any unresolved influence leak blocks that scoring path; spectral quality gains cannot waive it. The feature plan must turn this input into its reviewed threat model and executable proof matrix before approval.
