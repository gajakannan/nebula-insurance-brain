# F0018 database ownership, runtime roles and migration plan

**Design only:** proposed revisions 0021/0022 after current head 0020. Phase B design approved by operator `approve-phase-b` on 2026-12-27; no migration is deployed by planning. The inventory below comes from current ORM/Core definitions and migration 0004, not from a live database scan. Feature G0 compares it with pg_catalog and refuses unclassified actual tables. No DDL is executed by this planning action.

**Amendment, plan run `2026-12-28-1668e166`:** repairs plan-review findings CR-001, ARCH-002, ARCH-003 and ARCH-006. Amended design re-approved by operator `approve-phase-b` on 2026-12-28.

## Role and context boundary

`brain_owner` owns application schemas; `brain_migrator` is the offline migration identity. `brain_scope_guard` and `brain_bootstrap_guard` are NOLOGIN function/table owners without runtime membership. `brain_app`, `brain_worker`, `brain_scope_issuer`, `brain_operator` and `brain_provisioner` are NOSUPERUSER NOBYPASSRLS, do not own semantic tables, cannot CREATE in application/public schemas and cannot SET ROLE to any owner/guard. Revoke PUBLIC schema CREATE and PUBLIC function EXECUTE. Runtime grants are explicit SELECT/INSERT/column UPDATE only; brain_worker has no INSERT/UPDATE privilege on canonical_commit, canonical_fact_version, canonical_fact_change or commit_source_basis. Canonical acceptance is executed by the API coordinator under its separately authorized accepting principal; extraction workers have no execute_canonical_commit capability. no DELETE/TRUNCATE/DDL or session_replication_role privilege. Existing close-only and append-only triggers remain authoritative.

The trusted identity adapter alone uses the issuer pool, restricted to credential/principal/bootstrap functions and `issue_scope` EXECUTE. It holds no general semantic SELECT or write permission. A scope ticket contains a server-generated opaque 256-bit token (store only its digest), verified principal, tenant/KB, grant revision, target data role, backend pid and transaction ID, and a 30-second bind deadline. Issuance resolves current grants and server-owned resource metadata; request tenant fields cannot mint a ticket. `bind_scope` runs in the data transaction as a fixed-search_path SECURITY DEFINER function, locks/rechecks the principal revision, validates backend/transaction/role and single use, and writes protected `runtime_transaction_context`. A ticket authorizes scope binding only, never a business action; Casbin/current restrictions still apply. Expiry bounds bind time; operation authority/expiry is rechecked by the facade before effect/emission. No session GUC is an authorization source.

Context rows are keyed by backend pid + full transaction identifier; a fresh transaction cannot reuse a prior row. Guard functions reject absent/malformed context, wrong principal/revision or expiry. Pool rollback/commit and tests prove no inherited scope. Scope tickets are never returned to a browser/model, logged, put in outbox or serialized into an operator request. Ticket cleanup uses a bounded guard-owned maintenance function. No new network service/container is introduced.

Bootstrap function contracts: `resolve_verified_identity`, `load_current_authority`, `lock_current_authority`, `hydrate_resource_metadata`, `append_authentication_event`, `append_authorization_decision`, BFF session operations, rejection-window operations, `next_dispatch_scope`, `active_job_count`, and the provisioning functions `grant_capability`, `revoke_capability` and `list_capabilities`. Each has fixed SQL/return columns, verified-principal or verified-session binding, no arbitrary table/SQL argument and no source payload return. Authentication failure can write only its existing minimal unresolved authentication event. A browser session ticket is bound through the verified opaque session identity rather than a caller-supplied principal. These functions run with dedicated guard ownership, current-principal checks and audit; they are not a global RLS bypass. Control-function SQL and privilege tests are mandatory deliverables of 0022.

## Worker identity and cross-tenant dispatch

**Identity.** `BRAIN_WORKER_PRINCIPAL_ID` alone no longer establishes the worker's identity. The worker holds an OIDC service credential in the 0600 file named by `BRAIN_WORKER_CREDENTIAL_FILE`. `brain_security.service_credentials` exchanges it for an access token at the configured issuer, keeps the token in memory only and renews it before expiry. The issuer adapter verifies the token exactly as the API does and resolves the principal. `BRAIN_WORKER_PRINCIPAL_ID` stays as a required cross-check: startup is refused if the two differ. The same rule covers the worker loop, `--enqueue`, the package commands and `integrity_sweep`. If the identity provider is unavailable, no ticket is issued: the worker stops claiming, and an unfinished lease expires and is retried as today.

**Job actor.** A job's `payload.actor_id` must equal the verified worker principal. A mismatch goes through the existing authorization-denied path. Drain the queue before changing the worker principal.

**Dispatch.** `DocumentJobQueue.claim`, `DocumentResultImporter.run_one` and `OutboxDeliveryService.run_once` today look across all tenants, which row security forbids. Each pass becomes two steps:

1. The issuer adapter calls `brain_guard.next_dispatch_scope(principal_id, consumer)`. It returns one `(tenant_id, knowledge_base_id)` or no row; never a job ID, count or payload. It considers only KBs where the principal has current active membership and the consumer has eligible work. `consumer` is one of `document_job`, `document_import` or a registered outbox consumer ID. Only `brain_scope_issuer` may execute it.
2. The adapter issues a ticket for that scope. The existing claim, import or delivery query runs unchanged as `brain_worker`, and row security limits it to that KB.

- **Eligibility** matches the shipped queries: due `queued`/`retry` jobs, `running` jobs with an expired lease, undelivered import rows, undelivered outbox deliveries. Jobs with no attempts left count as eligible, so the scoped claim still marks them `failed` with `attempts_exhausted`.
- **Fairness:** the guard-owned `dispatch_cursor` stores the last dispatch time per principal, consumer and KB. The function picks the eligible KB dispatched longest ago (never-dispatched first, then by ID) and updates the cursor. With N eligible KBs, each is offered within N dispatches, so a busy tenant cannot starve another. Concurrent workers skip a locked cursor row.
- **Empty claim:** if another worker took the work first, the claim returns nothing and the loop asks for the next scope. The worker sleeps only when dispatch returns no row.
- **Order:** jobs stay oldest-first within a KB. Global oldest-first order across KBs is given up for fairness.

**Queue depth.** `DocumentJobQueue.depth` and `_admit` enforce one host-wide limit by counting all active jobs. Under row security that count would silently become per-KB. They call `brain_guard.active_job_count()` instead, which returns one integer across all KBs. Both `brain_app` and `brain_worker` may execute it; the shipped advisory lock is kept.

**Scoped sessions.** `brain_persistence.runtime_scope` supplies an async factory for the API and a sync factory for the worker. Each opens a transaction only with a ticket for a named scope. Every worker database site uses it, including heartbeat, fence, finish, retry, fail, cancel and authorization reads. The SQLite unit tests use an explicit unscoped adapter that refuses to start on a PostgreSQL engine.

## Policy templates

For each owner row, ENABLE and FORCE ROW LEVEL SECURITY and create both USING and WITH CHECK on `(tenant_id, knowledge_base_id) = brain_guard.current_scope()`. Missing scope raises a sanitized database scope failure. A parent-owned row resolves owner through its exact immutable parent key; require the same composite owner FK as the parent. Tenant-only identity rows require tenant equality; entity lookup also checks explicit entity_knowledge_base association before disclosure. No global raw read grant is given for principal, membership, resource_access or audit lookup. `membership`/`resource_access` remain owner-RLS for ordinary tenant access; bootstrap functions provide only the locked metadata needed before binding. Function-owner policies permit only the specific internal operation after its principal binding check.

Illustrative DDL shape for 0022 (instantiate every inventory row; do not execute during plan):

```sql
ALTER TABLE fact_slot ENABLE ROW LEVEL SECURITY;
ALTER TABLE fact_slot FORCE ROW LEVEL SECURITY;
CREATE POLICY fact_slot_scope ON fact_slot TO brain_app, brain_worker
 USING (brain_guard.matches_scope(tenant_id, knowledge_base_id))
 WITH CHECK (brain_guard.matches_scope(tenant_id, knowledge_base_id));
REVOKE ALL ON fact_slot FROM PUBLIC;
GRANT SELECT, INSERT ON fact_slot TO brain_app;
-- No runtime DELETE/TRUNCATE/owner membership. Canonical UPDATE grant permits
-- only the recorded range column; the existing close-only trigger checks it.
```

`outbox_event` uses EXISTS on canonical_commit with matching scope; content index links use their artifact/cell parent. Scope functions are STABLE only within the current transaction and never cached across transactions. Security-definer functions use qualified object names and fixed `search_path=pg_catalog,brain_guard`; no dynamic untrusted SQL. Schema preflight checks all definitions, ownership, grant options and PUBLIC privileges.

The migration ledger `alembic_version`, PostgreSQL system catalogs and extension-owned schemas (including ag_catalog) are control/extension metadata, not tenant semantic tables. Runtime has no DDL or raw extension graph write grant. Catalog comparison excludes only this explicit set; any other unclassified relation blocks cutover.

## Existing-table inventory

Every `RLS-*` case proves authorized own-scope read/write and zero cross-tenant/KB rows/writes under both actual data roles, plus missing context and pool reuse. `BOOT-*` cases prove allowed fixed-function operation, wrong-principal denial and absence of direct runtime SELECT/INSERT/UPDATE grants. A table absent from the catalog is an invocation/schema error rather than a passing test.

| Table | Authored source | Pattern | Ownership / exception | Required proof ID |
|---|---|---|---|---|
| `assertion` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-assertion` |
| `assertion_document_reference` | `assertion_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-assertion_document_reference` |
| `assertion_evidence` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-assertion_evidence` |
| `assertion_name_claim` | `assertion_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-assertion_name_claim` |
| `assertion_semantics` | `assertion_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-assertion_semantics` |
| `audit_event` | `models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-audit_event` |
| `authentication_event` | `models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-authentication_event` |
| `browser_login_attempt` | `browser_session_models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-browser_login_attempt` |
| `browser_session` | `browser_session_models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-browser_session` |
| `canonical_commit` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-canonical_commit` |
| `canonical_fact_change` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-canonical_fact_change` |
| `canonical_fact_version` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-canonical_fact_version` |
| `content_artifact` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-content_artifact` |
| `content_artifact_state_event` | `content_models.py` | Parent RLS | content_artifact.artifact_id | `RLS-content_artifact_state_event` |
| `content_block` | `content_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-content_block` |
| `content_repair_record` | `content_models.py` | Parent RLS | content_artifact.artifact_id | `RLS-content_repair_record` |
| `content_table` | `content_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-content_table` |
| `content_table_cell` | `content_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-content_table_cell` |
| `content_table_cell_block` | `content_models.py` | Parent RLS | content_table_cell(artifact_id,table_id,cell_id) | `RLS-content_table_cell_block` |
| `credential_rejection_window` | `browser_session_models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-credential_rejection_window` |
| `delegation` | `models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-delegation` |
| `document_artifact_lease` | `0004_document_jobs.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_artifact_lease` |
| `document_classification` | `document_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_classification` |
| `document_date_candidate` | `content_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_date_candidate` |
| `document_date_selection` | `content_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_date_selection` |
| `document_job` | `0004_document_jobs.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_job` |
| `document_job_event` | `0004_document_jobs.py` | Parent RLS | document_job.job_id | `RLS-document_job_event` |
| `document_job_outbox` | `0004_document_jobs.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_job_outbox` |
| `document_package` | `document_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_package` |
| `document_package_member` | `document_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_package_member` |
| `document_profile` | `document_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_profile` |
| `document_profile_selection` | `document_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_profile_selection` |
| `document_version` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-document_version` |
| `entity_identity` | `models.py` | Tenant RLS | tenant_id; KB association checked for entity_identity | `RLS-entity_identity` |
| `entity_knowledge_base` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-entity_knowledge_base` |
| `external_identity` | `models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-external_identity` |
| `fact_slot` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-fact_slot` |
| `fact_slot_qualifier` | `fact_slot_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-fact_slot_qualifier` |
| `knowledge_base` | `models.py` | Tenant RLS | tenant_id; KB association checked for entity_identity | `RLS-knowledge_base` |
| `learning_candidate_reservation` | `provenance_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-learning_candidate_reservation` |
| `membership` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-membership` |
| `ontology_change_record` | `ontology_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-ontology_change_record` |
| `ontology_impact_report` | `ontology_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-ontology_impact_report` |
| `ontology_module_version` | `ontology_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-ontology_module_version` |
| `ontology_release` | `ontology_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-ontology_release` |
| `ontology_release_module` | `ontology_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-ontology_release_module` |
| `ontology_release_review` | `ontology_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-ontology_release_review` |
| `ontology_release_selection` | `ontology_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-ontology_release_selection` |
| `ontology_term` | `ontology_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-ontology_term` |
| `outbox_event` | `models.py` | Parent RLS | canonical_commit.commit_id | `RLS-outbox_event` |
| `package_completeness_result` | `document_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-package_completeness_result` |
| `policy_release` | `models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-policy_release` |
| `policy_release_pointer` | `models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-policy_release_pointer` |
| `principal` | `models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-principal` |
| `principal_authority` | `models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-principal_authority` |
| `resource_access` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-resource_access` |
| `review_batch` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-review_batch` |
| `review_decision` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-review_decision` |
| `review_item` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-review_item` |
| `review_submission_attempt` | `provenance_models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-review_submission_attempt` |
| `semantic_interpretation_run` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-semantic_interpretation_run` |
| `session_event` | `browser_session_models.py` | Function-only control | Global identity/session/audit; protected narrow bootstrap functions, no direct runtime table privileges | `BOOT-session_event` |
| `source_document` | `models.py` | Owner RLS | tenant_id + knowledge_base_id | `RLS-source_document` |
| `tenant` | `models.py` | Tenant RLS | tenant_id; KB association checked for entity_identity | `RLS-tenant` |
| `workspace` | `models.py` | Tenant RLS | tenant_id; KB association checked for entity_identity | `RLS-workspace` |

## New tables (0021)

All rows below carry tenant_id/knowledge_base_id and actor/time or a same-owner composite parent FK plus timestamp. Use UUID PKs; all exact resource links use composite `(id,tenant_id,knowledge_base_id)` foreign keys. Apply Owner RLS to all except the separately guarded capability/ticket/control tables. Schema-versioned JSON follows the design schemas; checks and triggers enforce immutable records.

| Table | Required payload / keys |
|---|---|
| `source_authority_release` | policy_id/version, exact applicability key, effective range, approved rule JSON, actor/time |
| `source_authority_selection` | append-only `ACTIVATED`/`DEACTIVATED` events, approved release FK, applicability key, sequence, approval ref; insert trigger refuses overlapping active releases |
| `source_attestation` | exact document-version FK, family/context, actor/time, operator approval ref |
| `source_attestation_event` | append-only revoke/supersede event, attestation FK |
| `commit_context` | slot FK, context_key, actor/time and append-only binding revisions |
| `commit_attempt` | actor/slot/key identity, normalized proposal bytes/digest; immutable reservation record |
| `commit_attempt_event` | attempt FK, outcome, reason, commit/result/referral refs, policy basis, audit FK, time |
| `commit_source_basis` | commit FK, exact source-policy rule/release/version and attestation IDs |
| `commit_review_referral` | first attempt and current review_item FK, reason family, proposal fingerprint bytes/digest, generation; unique per principal/slot/fingerprint/family/generation |
| `commit_review_referral_assertion` | referral FK, exact assertion FK and revision; one row per cited assertion |
| `commit_referral_event` | append-only event type, referral FK, attempt/decision/commit/item refs, reason code, time |
| `operator_command` | actor/operation/key identity, canonical payload bytes/digest, resulting record and event IDs; immutable |
| `derivation_record` | result kind/ID, exact rule/version/decision ref, producing commit FK |
| `derivation_input` | derivation FK, exact input slot/version pair, evidence refs |
| `lifecycle_record` | typed lifecycle-event/v1, operator/authority/reason, semantic commit FK |
| `source_tombstone` | identity-only target/type, lifecycle record FK, restriction effect |
| `outbox_delivery` | event/consumer/version/generation key, fenced lease, attempts, acknowledgement |
| `outbox_delivery_attempt` | delivery FK, time/outcome/reason, append-only |
| `projection_receipt` | event/consumer/version/generation PK, source commit and payload digest; no source text |
| `operator_capability` | explicit principal/action/target ceiling, expiry/revision; administration-only grant table |
| `operator_capability_event` | append-only `GRANTED`/`REVOKED`, capability FK and revision, asserted provisioning operator, approval ref; function-only |

`operator_capability` is function-only, operator-provisioned control with explicit principal/action/tenant/KB/target ceilings and no runtime self-provisioning. Its execute_canonical_commit action narrows the existing commit-service grant; extraction principals have no such capability, and it grants no operator administration action. `scope_ticket`, `runtime_transaction_context` and `dispatch_cursor` (0022) are guard-owned control tables with no runtime table grants. `commit_attempt_event` is append-only; accepted `(attempt_id,outcome)` is unique, and the attempt identity is unique on tenant/KB/principal/slot/key. Referral uniqueness compares fingerprint bytes under a digest-key advisory lock; the fingerprint excludes the idempotency key. `commit_source_basis` is one-to-one with a source-backed canonical commit. `(derivation_id,input_version_id)` is unique; input versions and result references are owner-validated. Tombstones contain target identity only, never source payload.

## Migration and role cutover

1. **0021_f0018_commit_governance.py** creates new semantic tables/indexes/FKs/triggers and extends audit through a new owner-scoped basis/attempt event rather than rewriting historical audit rows. Existing outbox rows and processed_at stay unchanged. New outbox envelopes are versioned and old event rows are dispatched by an explicit legacy reader. Existing canonical_commit rows get no fabricated source authority or idempotency key. Activation state is derived from append-only events, so an exclusion constraint cannot express it; the service check under the exclusive key lock and the insert trigger enforce non-overlap. Validate interval shape and duplicate rule-family IDs as domain checks plus constraints. No migration activates a policy. `review_item.type` has no database CHECK, so `COMMIT_REFERRAL` needs no change to that table.
2. **Application upgrade before cutover:** route every canonical caller through coordinator, update F0011 bundle/consumers, provide basis/attestation/context setup. Refuse new acceptance without a complete basis; retain old history/read contracts. Introduce all runtime and bootstrap adapters before enabling RLS. Enumerate API, job submitter/importer, ontology operations, BFF, content/date/review readers, outbox and synchronous jobs. No fallback to the old administrative URL after failure. The connection inventory below names every owner.
3. **0022_f0018_runtime_isolation.py** preflight: enumerate pg_catalog tables, extensions, owners, column privileges, functions, triggers and current connection identities. Compare the complete inventory; abort with counts/IDs on unknown ownership/table or incompatible privilege, never repair data/provenance silently. Install narrow guard functions/roles/ticket tables, both RLS predicates and restrictive grants. The migration runs only as the offline migrator.
4. **DevOps cutover:** inject separate app/worker/issuer/operator/provisioner/migration DSNs through the existing secret mechanism. Replace all administrative fallback defaults in API/outbox/queue/submitter/ontology CLI composition and CI. Startup verifies role flags, owners, guards, FORCE RLS, policies and migration head before serving. Runtime configuration does not include migrator/owner credentials. Public configuration contains role/connection purpose names only.
5. Run the actual-role matrix and all affected consumer regressions in isolated local/CI PostgreSQL. At G0 expand the inventory for any new table introduced since 0020 before writing migration code. Existing data IDs/payloads/valid-recorded history must compare equal before/after upgrade.
6. Safe downgrade is a refusal after any F0018 semantic row or role cutover exists; no downgrade may disable isolation or discard audit. Empty pre-cutover schemas can reverse 0021 after explicit preflight. Operational rollback uses the prior compatible binary with the guarded schema and read-only maintenance if needed; never restore superuser runtime access. Production host and restore reapplication qualification remain F0026.

### Connection inventory

Found by searching the product for engine construction, DSN settings and `psql` use on 2026-12-28. Feature G0 repeats the search and stops on an unlisted owner.

| Connection owner | Role after cutover | Implementer |
|---|---|---|
| `engine/apps/api` (`config.py`, `deps.py`, `app.py`) | `brain_app`, plus the issuer pool | Backend |
| `engine/packages/brain-ontology/.../runtime.py` (release CLI) | `brain_app`, plus the issuer pool; administrative default removed | Backend |
| `engine/apps/worker/.../outbox_projector.py` | `brain_worker`, plus the issuer pool | Backend |
| `engine/apps/worker` content access, publication, submission lock, document delivery; `brain-jobs/queue.py`; `brain-persistence/content_operations.py` | Scoped sessions supplied by the caller | Backend |
| `neuron/packages/brain-ingestion/.../worker_cli.py` | `brain_worker`, plus the issuer pool | AI Engineer |
| `neuron/packages/brain-ingestion/.../submission.py` | Scoped sessions; no raw engine | AI Engineer |
| `neuron/packages/brain-ingestion/.../integrity_sweep.py` | `brain_worker`, plus the issuer pool; one KB per run as today | AI Engineer |
| `brain_commits.operator_cli` | `brain_operator`, plus the issuer pool | Backend |
| `scripts/ops/provision_capability.py` | `brain_provisioner` | Backend builds, DevOps runs |
| `engine/migrations/env.py` | `brain_migrator` through `BRAIN_MIGRATION_DATABASE_URL` | DevOps |
| `scripts/dev/provision_delegation.py`, `reconcile_authx.py`, `revoke_membership.py`, `seed_restore_drill_fixture.py`, `scripts/e2e/seed.py` | Offline administration: `brain_migrator`; never a runtime container | DevOps |
| `scripts/ops/backup.sh`, `restore.sh`, `verify_content.py` | Existing `BRAIN_OPS_DATABASE_URL`, kept separate from runtime; F0026 owns its requalification | DevOps |
| `neuron/benchmarks/f0005_qualification.py` | Test-only throwaway schema; not a runtime path | AI Engineer |

The issuer pool is a separate narrow credential in each process that needs tickets. `BRAIN_DATABASE_URL` keeps its name and means the `brain_app` connection. `BRAIN_WORKER_DATABASE_URL` keeps its name and means `brain_worker`. Startup fails if either connects as an owner, superuser or BYPASSRLS role.

## Sensitive derived/lifecycle access

RLS supplies structural tenant/KB defense; it does not replace current parent/classification/source and full dependency checks. Tombstones and current access revocations, but not source withdrawals, participate in shared ResourceEnvelope hydration for fact, content, review, provenance, document/profile and commit-replay paths. A restricted dependency refuses the entire result. No cache in this release stores grants or protected result payloads; no declassification exception is introduced. AGE/vector enforcement is explicitly future work.
