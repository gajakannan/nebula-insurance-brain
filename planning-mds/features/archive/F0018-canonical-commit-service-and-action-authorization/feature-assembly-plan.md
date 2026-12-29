# F0018 — Feature assembly plan

**NEBULA_PRODUCT_ROOT:** `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
**Plan run:** `2026-12-27-ac7e0cbd` — Phase A approved `approve-phase-a`; Phase B approved by operator `approve-phase-b` on 2026-12-27.
**Rework run:** `2026-12-28-1668e166` (Phase B) repairs plan-review `2026-12-28-6df3cc9a` (NOT READY). Re-approved by operator `approve-phase-b` on 2026-12-28; reconciliations R8–R17 list each change.

**Second rework run:** `2026-12-28-75fa138e` (Phase B) repairs plan-review `2026-12-28-667ff1ed` (CONDITIONALLY READY; CR-001 and CR-002). See R18–R20. Re-approved by operator `approve-phase-b` on 2026-12-28.
**Governing new decision:** proposed ADR-0086; accepted ADR-0041/0062/0077/0078/0083 remain controlling.

## Overview and topology

Add an application coordinator around the shipped temporal commit service. It selects exact approved source policy/operator attestation, locks/authorizes the entire basis, durably binds retries and persists reached non-applying reasons. Separate receiver acknowledgements, exact dependency/lifecycle hooks and runtime scope tickets complete the boundary. Existing API, worker, PostgreSQL, object-store and authentik topology stays in place; no frontend, model call, public administration endpoint, AGE/vector implementation or production rollout is added.

This plan is implementation-ready design, not source implementation or completion evidence. Generic template C# examples do not override this product's Python/FastAPI/SQLAlchemy stack. Requirements do not change during architecture; reconciliations below specify how they bind to actual shipped seams.

## Build order

| Step | Scope | Stories | Outcome |
|---|---|---|---|
| 1 | Governed policy and attestation | S0001 | brain-commits policy/store and explicit operator interface; immutable release/attestation and current context binding |
| 2 | Authorized commit coordinator | S0002/S0003 | same-UoW prepare/emission closure and exact reviewed source/ontology/contract basis |
| 3 | Durable refusal and idempotency | S0004/S0005 | post-rollback audit/referral sink, byte-bound attempts, preserved temporal algorithm |
| 4 | Consumer delivery and lineage/lifecycle hooks | S0006/S0007/S0008 | receiver receipts, exact version inputs, current tombstone restrictions |
| 5a | Scoped sessions in the engine | S0009 | Ticket and dispatch adapters, service credential, every engine connection owner moved to scoped sessions |
| 5b | Scoped sessions in the document worker | S0009 | **AI Engineer:** every `neuron/` connection owner moved to scoped sessions; worker regressions pass |
| 5c | Role isolation and safe cutover | S0009 | Independent Security design review passes, then 0022 ticket/bootstrap/RLS inventory, runtime configuration and actual-role proofs |
| 6 | Compatible delivery proof | S0010 | F0011 consumer inventory, all-AC matrix, regression/migration/coverage and fresh plan-review entry |

## Existing code (verified paths; modify in the feature action)

| File | Required change |
|---|---|
| `engine/apps/api/src/brain_api/routes/facts.py` | Replace route-local CanonicalCommitService composition with coordinator; keep current source closure and response guard; 200 replay / 202 referral dispatch. |
| `engine/apps/api/src/brain_api/schemas/facts.py` | Optional typed basis parser; service requires full authority before any acceptance; existing success serializer retained. |
| `engine/apps/api/src/brain_api/deps.py` | Inject coordinator, scoped store and trusted scope issuer; no current-principal payload trust. |
| `engine/apps/api/src/brain_api/app.py` | Wire coordinator and startup privilege/schema readiness guards; same topology. |
| `engine/apps/api/src/brain_api/config.py` | Distinct role-purpose DSNs without administrative fallback; secret values not logged. |
| `engine/packages/brain-security/src/brain_security/execution.py` | Opt-in prepare_reads/emission_reads and typed refusal_sink; one final commit, no nested read facade. |
| `engine/packages/brain-persistence/src/brain_persistence/authx.py` | Scope-ticket bridge and fixed bootstrap functions; retain pure evaluator, current locks and minimal durable decisions. |
| `engine/packages/brain-persistence/src/brain_persistence/repositories.py` | Preserve slot/history/attestation closure; write coordinator acceptance linkage; consumer-specific outbox adapter; refuse a REJECT on a `COMMIT_REFERRAL` item as a retraction basis. |
| `engine/packages/brain-persistence/src/brain_persistence/session.py` | Separate role-purpose factories and transaction-local ticket binding; no scope carried across pool checkout. |
| `engine/packages/brain-temporal/src/brain_temporal/commit.py` | Require coordinator acceptance proof on persistent path; retain STATE/EVENT/ETERNAL placement, review/content guards and source timestamps. |
| `engine/packages/brain-temporal/src/brain_temporal/outbox.py` | Consumer delivery port replaces global-only processed filtering; preserve explicit legacy event adapter. |
| `engine/apps/worker/src/brain_worker/outbox_projector.py` | Use worker data scope, consumer lease and idempotent receipt; remove superuser fallback. |
| `engine/packages/brain-persistence/src/brain_persistence/models.py` | Register additive commit models; no speculative provenance backfill. |
| `engine/packages/brain-security/src/brain_security/evaluation.py` | Reuse pure conjunctive logic; honor tombstone and access-revocation restrictions hydrated by adapters, never a role bypass. Source withdrawal is not an input (ADR-0083 D7). |
| `engine/packages/brain-jobs/src/brain_jobs/queue.py` | Take a scoped-session source instead of a raw engine for every method; claim runs inside one dispatched KB; host-wide depth through `active_job_count`. |
| `engine/apps/worker/src/brain_worker/content_submissions.py` | Scoped submission lock; extraction still has no new canonical grant. |
| `engine/apps/worker/src/brain_worker/document_delivery.py` | Scoped job/result import and authorization reads; importer asks dispatch for its KB; preserve F0014 selection fencing and zero direct canonical promotion. |
| `engine/packages/brain-persistence/src/brain_persistence/content_operations.py` | Current lifecycle/tombstone restrictions enter content hydration/access; preserve immutable artifact behavior. |
| `engine/packages/brain-persistence/src/brain_persistence/provenance.py` | Preserve exact lineage under new scopes; no disclosure if any dependency is tombstoned. |
| `engine/packages/brain-review/src/brain_review/decisions.py` | Submitting a decision on a `COMMIT_REFERRAL` item appends the matching referral event in the same transaction through a new repository port; stale resubmission relinks the new item. No automatic acceptance. |
| `engine/packages/brain-domain/src/brain_domain/review.py` | Add `ReviewItemType.COMMIT_REFERRAL`. |
| `engine/apps/api/src/brain_api/routes/reviews.py` | Regression for the new item type; same grants and source checks, no new route. |
| `engine/apps/api/src/brain_api/errors.py` | Add `source_basis_stale` (with `current_basis`), `idempotency_payload_mismatch` and `derivation_closure_refused`. |
| `engine/apps/worker/src/brain_worker/content_access.py` | Scoped sessions for metadata and authorization reads. |
| `engine/apps/worker/src/brain_worker/content_publication.py` | Scoped session for the publication authorization read and fenced publish. |
| `engine/packages/brain-ontology/src/brain_ontology/runtime.py` | Own issuer pool and scoped `brain_ontology` session; remove the administrative default DSN. |
| `engine/migrations/env.py` | Read `BRAIN_MIGRATION_DATABASE_URL`; no runtime DSN. |
| `neuron/packages/brain-ingestion/src/brain_ingestion/worker_cli.py` | **AI Engineer.** Build the worker data pool and issuer pool, verify the service credential, cross-check `BRAIN_WORKER_PRINCIPAL_ID`, dispatch before claim, import, enqueue and package commands. |
| `neuron/packages/brain-ingestion/src/brain_ingestion/submission.py` | **AI Engineer.** Replace every raw `Session(engine)`, `engine.begin()` and `engine.connect()` with a scoped session for the submitted tenant/KB; keep transaction boundaries and locks. |
| `neuron/packages/brain-ingestion/src/brain_ingestion/integrity_sweep.py` | **AI Engineer.** Scoped inventory query and per-artifact operations; verified worker identity. |
| `neuron/packages/brain-ingestion/src/brain_ingestion/document_worker.py` | **AI Engineer.** Regression only: queue methods keep their signatures; confirm heartbeat and fence under scoped sessions. |
| `scripts/dev/{provision_delegation,reconcile_authx,revoke_membership,seed_restore_drill_fixture}.py, scripts/e2e/seed.py` | DevOps. Use the offline administration DSN; remove the default administrative URL. |
| `docker-compose.e2e.yml, .env.example, docker/content-integrity-runbook.md` | DevOps. Separate role DSNs, worker credential file and migration DSN; placeholders only. |
| `docker/authentik/blueprints/nebula-brain-dev.yaml` | DevOps. Development service credential for the worker principal, if the seeded `brain-service` account cannot use a client-credentials grant. |
| `engine/pyproject.toml` | Register brain-commits application package in workspace/dependencies. |
| `engine/apps/api/pyproject.toml` | Depend on brain-commits; keep domain dependency direction. |
| `docker-compose.yml` | Inject distinct runtime roles and issuer configuration using existing secret conventions; no new container. |
| `.github/workflows/ci-gates.yml` | Actual-role migration/rollback/isolation and all affected consumer regressions before feature signoff. |
| `scripts/contracts/sources.yaml` | Add rows for the ten new schemas. Keep the released `canonical-commit-request` identity, source and digest unchanged. |
| `scripts/contracts/cases.json` | Add version 2 request cases, including every valid version 1 body; keep the version 1 cases. |
| `engine/packages/brain-temporal/tests/test_contract_examples.py`, `engine/tests/integration/test_f0010_migration.py` | Cover both request versions. |

## New files (proposed until implementation; never put absent paths in live KG bindings)

| File | Required purpose |
|---|---|
| `engine/packages/brain-domain/src/brain_domain/commits.py` | Frozen policy/attestation/basis/attempt/dependency carriers; no I/O. |
| `engine/packages/brain-commits/pyproject.toml` | Application package; depends on domain/security/temporal/contracts via ports, never persistence. |
| `engine/packages/brain-commits/src/brain_commits/coordinator.py` | CanonicalCommitCoordinator and guarded outcome flow. |
| `engine/packages/brain-commits/src/brain_commits/policy.py` | Exact source-policy evaluator and operator attestation validation. |
| `engine/packages/brain-commits/src/brain_commits/ports.py` | CommitStore, SourcePolicyStore, OperatorAuthority and ResultRef resolver protocols. |
| `engine/packages/brain-commits/src/brain_commits/lifecycle.py` | Typed recorder/tombstone hook; no physical purge. |
| `engine/packages/brain-commits/src/brain_commits/derivations.py` | Exact immutable dependency recorder and bounded closure. |
| `engine/packages/brain-commits/src/brain_commits/delivery.py` | Fenced delivery service and canonical-identifiers receiver interface. |
| `engine/packages/brain-commits/src/brain_commits/operator_cli.py` | Explicit verified operator command boundary, no browser route. |
| `engine/packages/brain-persistence/src/brain_persistence/commit_models.py` | 0021 semantic table metadata; owner/composite FK contracts. |
| `engine/packages/brain-persistence/src/brain_persistence/commits.py` | SQL coordinator store and durable post-rollback failure/referral transaction. |
| `engine/packages/brain-persistence/src/brain_persistence/runtime_scope.py` | Async and sync scoped-session factories, ticket binding, dispatch and bootstrap adapters, role startup verification. |
| `engine/packages/brain-security/src/brain_security/service_credentials.py` | Service credential file, token acquisition and in-memory renewal for the worker. |
| `engine/packages/brain-persistence/src/brain_persistence/operator_capabilities.py` | Capability check/lock and calls to the provisioning functions. |
| `scripts/ops/provision_capability.py` | `grant`/`revoke`/`list` for `operator_capability`; offline `brain_provisioner` credential. |
| `engine/migrations/versions/0021_f0018_commit_governance.py` | Additive semantic tables/checks/indexes/immutability. |
| `engine/migrations/versions/0022_f0018_runtime_isolation.py` | Preflight, guard functions, role grants and complete ENABLE/FORCE RLS inventory. |
| `engine/tests/integration/test_f0018_commits.py` | Source/review/refusal/idempotency/concurrency/remainder PostgreSQL proof. |
| `engine/tests/integration/test_f0018_delivery.py` | Crash before/after receiver effect, acknowledgement, generation and payload mismatch. |
| `engine/tests/integration/test_f0018_dependencies_lifecycle.py` | Exact inputs, typed events, tombstone and no phantom producer cases. |
| `engine/tests/security/test_f0018_runtime_roles.py` | Complete actual-role/owner/pooling/bootstrap table matrix. |
| `engine/tests/integration/test_f0018_migration.py` | 0020-to-0022 preserved history, failed preflight/startup and guarded rollback. |
| `engine/tests/integration/test_f0018_operator.py` | Seven commands, activation/replacement/rollback, capability grant/revoke/expiry, command replay and mismatch. |
| `neuron/tests/integration/test_f0018_worker_scope.py` | **AI Engineer.** Worker CLI under real `brain_worker`: claim, import, enqueue, package, sweep, two tenants, expiry and restart. |
| `engine/packages/brain-commits/tests/test_policy.py` | Pure policy applicability and negative matrix. |
| `engine/packages/brain-commits/tests/test_coordinator.py` | Pure failure/closure/outcome orchestration cases. |

## Detailed behavior, model and contracts

[commit-design.md](commit-design.md) specifies full application carriers/signatures, source selection, transaction/lock ordering, current evidence closure, retry/refusal flow, derivation/lifecycle semantics, HTTP statuses and the operator interface. [database-boundaries.md](database-boundaries.md) enumerates every existing table, new table/keys, role privileges, protected transaction binding, SQL policy template, bootstrap exceptions, migrations and safe cutover. These files are part of this assembly plan's implementation specification, not optional background. [contract-inventory.yaml](contract-inventory.yaml) binds all ten new schemas, including version 2 of the commit request, to exact producers and consumers and lists the request migration; [contract-examples.json](contract-examples.json) contains structural positive/negative cases. No API/schema content is regenerated into runtime packages during plan.

## Per-step logic and checkpoints

### Step 1 — policy/source attestation (S0001)

Implement domain carriers, policy service/ports/operator boundary, additive 0021 tables and SQL adapters. Derive operator/owner/approval fields from VerifiedOperatorContext. Validate schema, positive approval, exact policy key/full effective interval and attestation to immutable document version; lock selection/context revisions and publish new events rather than mutate historical releases. Implement release and activation as separate commands, the command-idempotency store and the capability provisioning tool. Initial GL candidate uses real predicate keys from the installed release and the ADR-0038 source-family matrix; it has no wildcard promotion/default. Run pure applicability fixtures and PostgreSQL release/revocation/replay cases. Checkpoint: $5M requested cannot beat issued $2M, a released but not activated policy cannot match, replacement and rollback switch versions atomically, an ungranted or expired capability refuses every command, a repeated command returns its original receipt, wrong field/context/date/attestation cannot match, no rule/conflict never changes truth, unauthorized policy/attestation commands leave zero rows.

### Step 2 — coordinator and review boundary (S0002/S0003)

Wire CanonicalCommitCoordinator at every persistent acceptance caller. Existing review submission only appends its own decision/correction/reservation. Extend the authorization facade with same-UoW prepare/emission callbacks; preserve the existing source/provenance/attestation checks and response guard. Reject stale exact assertion/ontology/bundle/policy expectations; rederive slot restrictions as a conjunction. Keep the low-level temporal algorithm as the sole placement implementation. Checkpoint: source-revoked/copied-attestation/review-content/stale-ontology negatives return no protected result and no success rows, across all temporal kinds and relationship/member slots; a reviewer grant alone cannot commit.

### Step 3 — durable non-application and retry (S0004/S0005)

Add attempt identity unique constraints and canonical byte equality, safe 200 result replay, 409 key/payload mismatch, 202 authorized source referral, 409 stale basis with the current basis, and typed post-rollback refusal sink. Keep original temporal 422/409 semantics. Failure/referral persistence reacquires current authority, writes minimal failed decisions and one actionable referral atomically, and cannot report a referral if that transaction fails. Checkpoint: failures at each write leave zero success effects; two sessions yield one winner; duplicate key/payload returns the original IDs without duplicate events; revoked replay denies; the same refused proposal under two different keys creates one task with separate attempt attribution; each code in the refusal table produces its stated status and referral outcome; each closure row is observed; when the response is dropped after the database commit, resending the same request returns the original IDs with no second effect, even though the expected revision is now stale.

### Step 4 — events, dependencies and lifecycle (S0006–S0008)

Implement consumer-specific delivery/attempt/receipt rows, scoped SKIP LOCKED leasing and fenced acknowledgement. The built-in canonical-identifiers receiver and its acknowledgement share a transaction; later external receivers need durable inbox keys. Exact input versions/rules are owner/entitlement/cycle checked and committed with an existing result; ASSESSMENT producer remains unavailable. Lifecycle recording consumes F0010 vocabulary and immediately applies current grant/tombstone restrictions without claiming purge/restore. Checkpoint: crash before/after receiver effect converges, independent consumers/generations do not consume each other's work, input V1 stays V1 after V2, deletion intent returns no protected content while retraction preserves history; after withdrawal existing reads are byte-identical and a new citing proposal is referred with `source_withdrawn`.

### Step 5 — actual-role isolation (S0009)

**5a (Backend)** delivers the scoped-session, dispatch and credential adapters and moves the engine owners. **5b (AI Engineer)** moves the `neuron/` owners onto the 5a interface; 5a must be merged first. **5c (Backend and DevOps)** starts only after Security independently reviews the issuer, guard functions, dispatch and provisioning design and records PASS (see authorization-review.md, F0018 section).

Install 0022 only after adapters are compatible; use the complete inventory and fixed bootstrap function boundary. Separate data/issuer/operator/owner credentials, require the operator-provisioned execute_canonical_commit ceiling on accepting service principals and exclude extraction principals, remove all superuser fallbacks and require startup privilege checks. Context binding must not trust caller tenant GUCs. Preflight refuses unknown tables/ownership and unsafe downgrade. Checkpoint: each inventoried table passes own-tenant/KB and negative cases under actual app/worker roles; identity/BFF/job/content/ontology/review consumers and every worker CLI command still work; with work queued in two tenants, both progress and neither can read the other; the host-wide queue limit still counts both; runtime roles cannot change trigger enforcement, own tables, create privileged functions or use an owner's role. Missing scope, pooled reuse and issuer-on-data-pool configuration all fail closed.

### Step 6 — delivery and receiving obligations (S0010)

Adopt schemas through the F0011 source manifest and generated snapshots/offline bundles, following `request_v2_migration` in contract-inventory.yaml as one change. Prove that the version 1 source still has its released digest. Refresh the consumer map and shared Python JSON Schema/generated Pydantic/AJV cases; run all changed API/service fast tests plus existing compatible suites, real PostgreSQL migration/security/integration proofs and >=80% changed executable-line coverage. No runtime proof is claimed by plan. Before feature G0 require fresh plan-review and Architect hint/blast receiving checks from F0010. Feature G0 must verify actual files/migration head/role inventory and amend this plan explicitly if they changed; never silently substitute schemas/authority rules.

## Mutation traceability

No screens: all mutations are API, internal service, operator or receiver operations. Each row requires fresh authorized persistence/zero-effect proof, not render/log-only evidence.

| Story | Entry/action | Service / carrier | Authorization | Concurrency / validation | Audit and observed proof |
|---|---|---|---|---|---|
| S0001 | verified operator release/activate/deactivate/attest/revoke/context command | SourceAuthorityPolicyService; release/attestation schemas | explicit operator capability on exact target; data scope ticket | immutable version/selection lock; command key with byte comparison; stale or overlapping activation refused | policy/attestation audit + outbox; fresh exact release/source read |
| S0002 | POST existing fact commits | Coordinator.submit; basis + CommitProposal | current fact_slot:commit + explicit accepting-service ceiling + every evidence dependency | exact revision + sorted locks; missing/denied -> 404, stale -> review/409 | full policy/actor basis in atomic success; restricted source negatives |
| S0003 | existing review submit then explicit commit | existing ReviewDecisionService; coordinator | existing annotate remains distinct from commit | shipped action/content/time binding and stale decision checks | original/child/decision and separate accepting actor |
| S0004 | failed commit and internal entitled attempt read | typed refusal_sink; attempt/referral | reacquired root/source authority; no denial task | rollback-first and referral key equality; 503 on durable sink failure | failed decision/reason + one task; zero success counts |
| S0005 | new commit/retry/race | attempt identity + temporal result | current disclosure on replay | unique key + bytes; one expected-revision winner | original result IDs, no second canonical/outbox effect |
| S0006 | scoped worker delivery | OutboxDeliveryService; event/receipt | worker own current scope; no canonical grant | event/consumer/generation key + lease fence | atomic receipt/ack; kill/restart before/after effect |
| S0007 | registered result in same UoW | DerivationRecorder; exact dependency schema | all input/evidence READ + applicable source authority | same-owner refs; cycle/depth/ref bound; no phantom producer | immutable input links with result and audit |
| S0008 | verified operator lifecycle; canonical retraction hook | LifecycleRecorder; shipped vocabulary + record | exact explicit capability/current target; reviewed retraction unchanged | type/effect validation + request idempotency | content-free record, immediate current restriction, no purge claim |
| S0009 | migrator then actual API, worker loop, worker CLI, sweep and ontology CLI startup/transactions | 0022 + runtime_scope and dispatch adapters | separate admin and data roles; no owner fallback | catalog preflight/context binding/pool isolation | actual-role privilege and every-table proof |
| S0010 | feature action proof commands | F0011 pipeline + regression harness | fixtures use real scopes; no frozen holdout | deterministic schema/consumer and migration comparison | all ACs, coverage and independent story signoff |

## All-AC implementation/proof mapping

Every range below expands to the seven separately numbered criteria in that exact story. The ordered proof list maps one-to-one to AC1 through AC7; no criterion is satisfied by an unrelated suite pass.

| Story | Step / proposed proof file | AC1 → AC7 proof cases |
|---|---|---|
| S0001 | 1 / brain-commits/tests/test_policy.py + test_f0018_commits.py + test_f0018_operator.py | immutable approved release that matches only after activation; $5M/$2M; wrong/no rule and deactivated rule; contradiction referral (pure two-release case and competing authoritative assertions); GL information classes; exact operator attestation positives/negatives; correlated safe policy audit |
| S0002 | 2 / test_f0018_commits.py | conjunctive grants; complete source closure; later-evidence restriction; exact revisions/admission; mid-operation revocation; no confidence/mood/completeness authority; full audit atomicity |
| S0003 | 2 / test_f0018_commits.py | no auto acceptance; separate actor allow; reviewed action/content binding; missing-answer temporal metadata; review replay/reservation; approved policy before referral resolution; reviewer/acceptor attribution |
| S0004 | 3 / test_f0018_commits.py | persisted temporal code; durable no-rule/conflict task; every row of the refusal table; task dedup across keys and generations; current disclosure; sink-failure zero success; append-only losing-attempt audit |
| S0005 | 3 / test_f0018_commits.py | failure at every write; replay, dropped response after commit, and mismatched bytes; revoked replay; two-session one winner; kind/member/remainder matrix; actual-role immutability; four timestamps/read-your-write |
| S0006 | 4 / test_f0018_delivery.py | atomic producer event; kill before effect; kill after effect; failed consumer durability; reserved AGE IDs only; rebuild/current grants; actual worker scope/log hygiene |
| S0007 | 4 / test_f0018_dependencies_lifecycle.py | exact V1/rule links; missing/foreign/cycle; all-input current read; rollback/no duplicate; F0065 contract hook; no absent producer/backfill; V2 leaves V1 links/no learning |
| S0008 | 4 / test_f0018_dependencies_lifecycle.py | four-type substitution; withdrawal/revocation distinction; content-free identity tombstone; event atomicity/retry; current dependent refusal; operator denial by missing, expired and wrong-command capability; F0026 hook without purge/restore claim |
| S0009 | 5a–5c / test_f0018_runtime_roles.py + test_f0018_migration.py + neuron test_f0018_worker_scope.py | role flags for API, worker, issuer, operator and provisioner; trigger enforcement; exhaustive table inventory; every-table two tenants/two KBs; context/pool reuse and worker tenant switch; bounded bootstrap and dispatch; preflight/preserved IDs/unsafe rollback |
| S0010 | 6 / shared contract harness + all F0018 proof files | F0011 consumers/conformance, including both request versions and the unchanged version 1 digest; observed GL example; all shipped semantic negatives; PostgreSQL failure matrix; legacy no-fabrication/cutover; all-AC signoff/coverage; holdout/plan-review/hint-blast receiving obligations |

## Verification commands and owners

Commands below are feature-action deliverables using the product's uv workspace; new test paths are intentionally absent until implementation. Backend owns pure/unit and service integration tests; QE maps each numbered AC to observed output. Security reviews scope/ticket/bootstrap/referral disclosure and runtime-role proofs. DevOps owns DSN cutover, upgrade/startup/rollback/CI proofs. Architect reviews preserved invariants, dependency contract and schema/graph reconciliation. **AI Engineer implements step 5b, the `neuron/` files and its worker-scope tests**, because only that role may write `neuron/**`. The work is connection scoping and identity: no model, prompt or extraction behavior changes, and regressions verify no new business-write capability. No hand-written frontend work is assigned; the generated experience contracts are refreshed by the F0011 pipeline for the added review item type.

```bash
uv run --project engine pytest engine/packages/brain-commits/tests
uv run --project engine pytest engine/tests/integration/test_f0018_commits.py engine/tests/integration/test_f0018_delivery.py engine/tests/integration/test_f0018_dependencies_lifecycle.py engine/tests/integration/test_f0018_migration.py engine/tests/integration/test_f0018_operator.py engine/tests/security/test_f0018_runtime_roles.py
uv run --project neuron pytest neuron/tests/integration/test_f0018_worker_scope.py
uv run --project neuron pytest neuron/tests neuron/packages/brain-ingestion/tests
uv run --project engine pytest engine/tests engine/packages/brain-temporal/tests engine/packages/brain-security/tests engine/packages/brain-review/tests engine/packages/brain-persistence/tests
```

Feature G0 confirms these commands match then-current workspace markers/database fixture variables and records exact executable invocations; PostgreSQL-dependent tests must run rather than skip. Run the existing F0011 generation/conformance commands documented in its archived GETTING-STARTED, and the current product semantic/lifecycle checks. Contract snapshots and current source consumer manifests, not hand-edited generated models, are authoritative. All 70 ACs require independent observed evidence and >=80% changed executable lines before feature approval.

## Reconciliations and scope limits

- R1: idempotency_key is present in the shipped request carrier, but no durable equality/reservation exists in the current temporal service. S0005 therefore adds a coordinator store instead of assuming it already works.
- R2: the current worker only marks processed_at. S0006 adds the smallest functional identifier-receipt consumer and separate acknowledgements; it does not claim AGE/vector projection delivery.
- R3: existing strict request schema says positive evidence minItems=1; the shipped reviewed retraction intentionally uses empty positive evidence. Version 2 of the request schema accepts an empty array structurally and delegates reason-aware nonempty/lineage enforcement to the preserved ADR-0083 path. This makes the description match the approved S0003/S0005 behavior rather than broadening authority.
- R4: preserving legacy read/history shape does not allow unattended legacy writes without source authority. Structurally old bodies are routed to review after authorization and require an explicit refreshed basis/key to accept; no metadata is guessed.
- R5: derived assessment creation/interaction and F0065 H1–H3 rework remain its separate plan. The exact-version ResultRef/permission hook is supplied here; absent assessment producers fail explicitly.
- R6: no pre-existing F0018 assembly plan exists. All existing accepted temporal/review/authority ADRs remain in force; new ADR-0086 stays Proposed until its proof and separate acceptance.
- R7: the framework's optional product API-profile/guide paths do not exist in this product; SOLUTION-PATTERNS pattern 3 and the existing OpenAPI contract govern the root paths/status/error behavior.
- R8 (CR-001): the plan had no `neuron/` files and marked AI N/A. Steps 5a–5c, the file rows, the connection inventory and the AI Engineer assignment close this.
- R9 (CR-001): cross-tenant claiming is replaced by `next_dispatch_scope` plus a scoped claim. Global oldest-first order becomes fair rotation across KBs. The host-wide queue limit, which row security would have silently narrowed, uses `active_job_count`.
- R10 (ARCH-001): activation is a separate operator command with replacement, rollback and deactivation. Release never activates.
- R11 (ARCH-002): seven commands map to capabilities, records and events; `operator_command` stores command idempotency; `provision_capability.py` grants capabilities.
- R12 (ARCH-003): every refusal code is classified; referral item, anchor, assertions, identity and closure are defined. PRD "Architect decisions after G3" and S0004 delegate this taxonomy.
- R13 (ARCH-004): basis fields may state "none expected"; `read_basis` and the 409 body supply the current basis without a new endpoint. A stale basis is a 409, not a referral; S0002 AC4 permits either.
- R14 (ARCH-005): referral identity excludes the idempotency key.
- R15 (ARCH-006): withdrawal never affects reads, as ADR-0083 D7 requires; it stops new acceptance.
- R16 (ARCH-007): threat-model inputs are recorded in authorization-review.md, and independent Security review is a hard stop before 0022 code.
- R17 (ARCH-008): the proposed commit API has one 503 entry and lists the new 409/422 codes. The older duplicate `BadRequest` entry, which parsers already ignored, is removed.
- R18 (PR 96 CI): contract changes stay out of the installed sources during planning. The `brain-api.yaml` changes live in `commit-api-design.yaml`. `brain-api.yaml` is an input to the generated bundle; the request schema is pinned by digest.
- R19 (CR-001 of plan-review `2026-12-28-667ff1ed`): the changed request is the new contract `canonical-commit-request-v2`, not an edit of the released one. Version 1 never changes. The operation selects the version. This replaces the earlier option of updating the version 1 pin, and nothing about it is left to G0.
- R20 (CR-002 of the same review): an uncertain commit is settled by deliberately resending the identical request with the same key. The earlier text named a lookup that no HTTP caller could perform.

## Retrieval receipt and risks

F0018 routing was partial and returned only its reserved feature path. Scoped discovery followed exact named dependencies and the CanonicalCommitService defines/callers query, then the actual facts route, facade, persistence models and outbox worker. Raw files establish the implementation gaps above; KG is routing only. New names must be checked with defines lookup before implementation and bindings added only after paths exist. The plan run stores retrieval/escalation evidence; feature G0 captures its own pre-build graph and hint/blast receipt.

The largest integration risk is 0022's global role/bootstrap cutover. The exhaustive inventory, narrow fixed functions, credential-purpose startup checks, consumer regression matrix and fail-closed preflight mitigate it. No rollback disables RLS/immutability. Source authority is explicitly attested by the operator, not proven by extraction. Production host, retention schedules and full isolation/delete/restore qualification stay with F0026. All open technical choices for this bounded feature are settled in the referenced design; the original Phase B was approved by operator `approve-phase-b` on 2026-12-27 after green G4/G5 pre-approval validation. The run journal/manifest record final publication.

## G0 reconciliation (feature run 2026-12-28-90eafada)

Feature G0 re-checked every path, the migration head, the table inventory and the connection inventory against product commit `e85b165`. All existing-file rows resolve, no proposed file exists yet, the head is 0020, and the 65-table inventory equals the tables defined in code. Four corrections follow. No AC, contract, authority rule or schema changes.

- R21: the connection inventory missed one owner. `scripts/contracts/check_stored_fact_versions.py` (F0011 stored-contract sweep) opens its own engine from an operator-supplied environments file. It is offline administration, like `scripts/ops/verify_content.py`: it uses the DevOps-held offline credential, never a runtime DSN, and never runs in a runtime container. Owner: DevOps.
- R22: `CanonicalCommitService` and the commit route also have callers outside the runtime: `scripts/dev/seed_restore_drill_fixture.py` and the F0001–F0014 test suites. When the `acceptance_proof` argument becomes required, each moves to the coordinator or to an explicit test-only proof in the same change. A route test that expected 201 for a body without `basis` is updated to supply one, or to expect the 202 referral.
- R23: the local Compose database is at 0019, not 0020. Proofs use databases created and dropped by the tests. This run does not migrate or cut over the shared Compose database; that stays an explicit DevOps step.
- R24: PostgreSQL roles belong to the cluster, not to one database, while tests create many databases in one cluster. Migration 0022 therefore creates each role only if it is absent, refuses a pre-existing role whose flags are wrong, and never drops a role on downgrade. Grants and policies stay per database.
- R25: "provisioned for extraction" (S0002 AC6) is derived in the database, not declared by an operator. `brain_capability_is_extraction` is true for a principal that owns a document job payload, or that executes an unrevoked delegation whose ceilings include `interpret`. It is checked when the commit ceiling is granted and again each time it is locked, so a principal that starts extracting later loses the ceiling at once.
- R26: the policy `domain` is a server constant (`commercial-pc`, a constructor parameter of the coordinator). No request member supplies it.
- R27: the policy predicate key is `fact_slot.predicate_key`. A legacy pilot slot has none, so its exact stored `slot_type` stands in. Nothing is normalized or guessed.
- R28: `basis.assertions` and the source evaluation cover the supporting evidence and the ending evidence. Otherwise an advisory source could end an issued fact. Ending evidence adds no answer to the conflict check, because it states an end and not a value.
- R29: `read_basis` does not run the F0006 eligibility check: that check needs source reads staged in the mutation's own transaction. Submission runs it.
- R30: a commit takes the slot's `resource_access` row `FOR UPDATE`, because it may tighten that row. A protected read of the same slot holds it `FOR SHARE`, so a commit waits for an open read to finish instead of racing it.
- R31: `verify_acceptance` also refuses a decision that already accepted another commit, so an acceptance proof is single-use.
- R32: shipped tests whose history predates F0018 seed it through the low-level service with a test-only repository (`brain_testing.commits`). Tests on schemas below 0021 stand in a `brain_tombstoned` function that finds none, because current code reads tombstones and those schemas cannot hold one.
- R33: a derived fact's slot also depends on the slots of its inputs, so a result is never readable without current access to them. Slots that would depend on each other are refused before any write.
- R34 (Security review, SD-05): a deletion's capability target is its single tombstone; a deletion with several targets needs a capability for the whole KB.
- R35 (SD-10, SD-13, SD-14): one active capability per principal, scope, action and target; at most 90 days; events also record the database login, client address and time. 90 days is the Architect's proposal; Security confirms or changes it.
- R36 (SD-01 to SD-04, SD-06 to SD-09): the role, ticket, function and privilege design in [database boundaries](database-boundaries.md) was amended after the independent review. There is one issuer login per process, a fourth data role `brain_ontology` for the release CLI, a contract row per function and a table × role matrix. Tests compare both with `pg_catalog`.
- R37: library services that no process runs yet get no write privilege in 0022. Their tests keep the migration login.
- R38: `read_attempt` also takes the slot. Under row security no attempt is visible before the slot opens its knowledge base, so a lookup by attempt ID alone could never work with the real logins.
- R39: one API request reaches one knowledge base, that of its lowest resource ID. A review batch that mixes knowledge bases, or a commit that cites a source of another one, ends in the generic 404 and writes nothing; before 0022 some of these gave 422 `absence_scope_out_of_scope`. The audit keeps the reason in `denial_cause`.
- R40: a worker scope carries no delegation, so a delegated document job would be denied. No shipped submitter creates one. A later feature that needs it must add the delegation to dispatch and to the scope request.
- R41: the restore drill could not restore a dump of the Compose database, because the image had already created the extension schemas. `restore.sh` now starts from an empty database. It also creates the runtime roles and restores owners, which 0022 needs.
- R42: the API container of the end-to-end stack no longer migrates. `scripts/e2e/run.sh` does it in one-off containers, so the API holds only its own two logins.
- R43: `GET /packages/{id}` found the package before any knowledge base was open, so the real API login got `brain_scope_missing` (500). `issue_scope` now also resolves the owner of a `document_package`, and the route opens that scope first. An unknown package and an unreachable one end in the same audited 404. All HTTP suites on PostgreSQL now run as `brain_app`.
- R44: a referral whose review item is replaced (decision on an outdated assertion) gets a review batch of its own, as at opening. Without one, no reviewer could decide the replacement.
- R45: the F0009 trigger that ties a refused review submission to its authorization reads `audit_event`. Under `brain_app` it failed, so a competing decision gave 500. It now runs with the rights of `brain_bootstrap_guard`. No other trigger reads a table that its writer cannot read.
- R46: the closed audit list of `brain_ontology` lacked `ontology_release_install_extension`, so the always-refused extension command failed with an unknown-event error instead of its refusal. The ontology suites now run with the real login.
- R47 (G3 finding CR-F18-01, high): an accepted answer must be the answer its cited sources state. Every assertion cited in `evidence_refs` must have exactly the slot's predicate (else 422 `ASSERTION_INELIGIBLE`) and, in the slot's canonical form, exactly the proposed answer (else 202 `source_authority_conflict`). A valid correction decision replaces what the corrected assertion states. A reviewed missing answer, ending evidence and uncited evidence behind a derivation input state no answer (R54 says what follows). No mapping exists from extraction field names such as `each_occurrence_limit` to predicate keys, and none is guessed: until a released mapping or an assertion with the predicate key exists (F0024), such an assertion cannot support a fact of an identity-v1 slot. An assertion's subject is a reference inside its document and cannot be compared with the slot's entity; the operator's context binding carries that link.
- R48 (CR-F18-02): once an attempt is accepted, a failing resend or a losing identical request records nothing.
- R49 (CR-F18-03): commits also take shared locks on every cited assertion and on the slots of derivation inputs. A deletion takes the same locks exclusively (documents, assertions, slots, in that order) before its tombstone locks.
- R50 (CR-F18-04, CR-F18-05): an ACCEPT on a commit referral is no derivation decision record. A derived result also answers for the evidence behind its inputs when it cites evidence of its own, so its basis names those assertions.
- R51 (CR-F18-07): a capability that is missing in a read is audited as denied.
- R52 (CR-F18-06, not changed): a non-exclusion integrity error stays 409 `concurrent_commit` without detail. F0008's security review fixed that behaviour, and its test holds it.
- R53 (SEC-F18-01, SEC-F18-02): 0022 and process start refuse any member of an owner, guard or migrator role other than `brain_migrator` in the first three. `write_audit` adds the bound scope to an event that names none and refuses an event time more than five minutes from the database clock (R57 replaces the time rule).
- R54 (CR-F18-10, CR-F18-12, completes R47): an answer needs at least one assertion in `evidence_refs` that states it; without one the commit is 422 `ASSERTION_INELIGIBLE`. Only two proposals need none: a reviewed missing answer and the result of a registered derivation rule. So an end revision must cite the source of the answer again. `NOT_FOUND` and `NOT_STATED` agree only with a cited assertion that is empty or states the same absence, never with text that has no canonical form. Every other state, such as `EXPLICIT_NEGATIVE`, must be stated by the source like a value (CR-F18-15). An assertion that states qualifiers is ineligible, because no released mapping compares them with the qualifiers of a slot.
- R55 (SEC-F18-11, CR-F18-11): a derivation is accepted only under a registered rule and version (`DELIVERED_RULES`). F0018 delivers no producer, so the set is empty and every submitted derivation is 422 `derivation_closure_refused`. Tests register a synthetic rule. A derived result may not contradict evidence that it cites itself. F0065 registers the first rule, and its producer must bind the decision record to the result it decides.
- R56 (CR-F18-13): after the write and in the same transaction, the commit asks whether anything the slot now rests on has a tombstone. If so, the whole commit is refused with 422 `ASSERTION_INELIGIBLE`.
- R57 (SEC-F18-02, SEC-F18-12, replaces the time rule of R53): an audit event with a time more than five minutes from the database clock is kept, and its payload also carries `database_time`, set by the database only. Refusing it lost the record of a slow operation. The same holds for operational and authentication events. `write_audit` refuses a payload that is not a JSON object.
