# F0018 database ownership, runtime roles and migration plan

**Design only:** proposed revisions 0021/0022 after current head 0020. Phase B design approved by operator `approve-phase-b` on 2026-12-27; no migration is deployed by planning. The inventory below comes from current ORM/Core definitions and migration 0004, not from a live database scan. Feature G0 compares it with pg_catalog and refuses unclassified actual tables. No DDL is executed by this planning action.

**Amendment, plan run `2026-12-28-1668e166`:** repairs plan-review findings CR-001, ARCH-002, ARCH-003 and ARCH-006. Amended design re-approved by operator `approve-phase-b` on 2026-12-28.

**Security amendment, feature run `2026-12-28-90eafada`:** answers SD-01 to SD-04, SD-06 to SD-09, SD-11, SD-12, SD-15, SD-16, SD-18 and SD-19 of the independent design review. It replaces the role, ticket, function and policy sections and adds the function contracts and the privilege matrix. It was written after the operator's approval above; the operator reviews it with the run at G4.

**0022 amendment, same run:** written with the 0022 code. It answers the binding conditions SD-20 to SD-26 of the design re-review and corrects what the implementation showed: the job tables store `uuid`, content tables have their own owner columns, and a pool return needs `DISCARD ALL`.

## Role and context boundary

Schema `brain_guard` holds the control objects. Every role below is NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOREPLICATION and NOINHERIT. Unless the row says otherwise it is NOBYPASSRLS, owns nothing and is a member of nothing.

| Role | Login | Purpose |
|---|---|---|
| `brain_owner` | no | Owns every application table and sequence, and every trigger function except `brain_f0009_attempt_guard`. Under FORCE row security it sees no rows, because no policy names it. |
| `brain_scope_guard` | no | Owns `scope_ticket`, `runtime_transaction_context`, `dispatch_cursor`, `issuer_principal`, `audit_event_kind` and the context readers. |
| `brain_bootstrap_guard` | no | Owns every other `SECURITY DEFINER` function. Reads and writes only through the explicit policies in the matrix. |
| `brain_app`, `brain_worker`, `brain_operator`, `brain_ontology` | yes | Data roles: API, document and outbox worker, operator CLI, ontology release CLI. |
| `brain_app_issuer`, `brain_worker_issuer`, `brain_operator_issuer`, `brain_ontology_issuer` | yes | One issuer per data role. Function execution only; no table privilege. |
| `brain_provisioner` | yes | Offline capability and issuer-binding functions only. |
| `brain_migrator` | yes | Offline only. BYPASSRLS, member of the owner and guard roles. Never in a runtime configuration. |
| backup login | yes | The existing `BRAIN_OPS_DATABASE_URL` login. It needs BYPASSRLS: `pg_dump` sets `row_security = off`, so without it the dump fails and never silently omits rows. |

Database rules:

- PUBLIC loses `CREATE` on schemas, `EXECUTE` on every application function, and `TEMPORARY` and `CONNECT` on the database. Runtime roles get `CONNECT` on this database only, never `TEMPORARY`. Default privileges are set globally for each creating role, so a later function is not public either.
- Every function, including the trigger functions of 0007 to 0020, has a fixed path that ends in `pg_temp`. `SECURITY DEFINER` functions use `pg_catalog, pg_temp`, qualify every relation and contain no dynamic SQL. One trigger function is among them: `brain_f0009_attempt_guard` checks a refused review submission against `audit_event`, which no data role may read. `brain_bootstrap_guard` owns it, and it compares the new row only.
- No data role has DELETE, TRUNCATE, REFERENCES, TRIGGER or DDL. Column UPDATE is listed in the matrix.
- 0022 creates login roles without a password. It refuses an existing role whose flags, memberships or role settings differ, and any member of an owner, guard or migrator role other than `brain_migrator` in the first three. Process start checks the same. Login roles get `lock_timeout`, `idle_in_transaction_session_timeout` and `statement_timeout` defaults. A role can change its own timeouts, so these limit accidents, not a hostile session; the runbook shows how to terminate one.

### Tickets and transaction context

1. The adapter opens the data transaction and reads its backend pid, full transaction ID and start time.
2. On the issuer pool it calls `issue_scope`. The target data role follows from the issuer's `session_user` and is never an argument. The function resolves the scope from its own reads: from a resource's stored owner, from the owner of a document package (resource type `document_package`; a package has no access record of its own, its members decide), or by checking a named KB. It stores the digest of a random 256-bit token with principal, acting principal, delegation, tenant, KB, authority revision, data role, pid, transaction ID, start time and a 30-second bind deadline.
3. In the data transaction `bind_scope(token)` compares `session_user`, pid, transaction ID and start time, consumes the ticket, locks the authority rows of both principals FOR SHARE, and resolves the grant again under that lock. It then writes the one context row of this backend.

Rules:

- **One scope per transaction.** `(data role, pid, transaction ID)` is unique on the ticket, so an issuer can only collide with its own data role (SD-25), and the issuer commits on its own connection, so a savepoint rollback cannot obtain a second ticket. Rebinding the same ticket after a savepoint rollback gives the same scope. A bind over an existing context is refused.
- **Two results.** A *scoped* context names a tenant and KB. An *identity* context names the principals only. The caller is not told which one it got or why. The ticket and context keep one closed cause code (`resource_unknown`, `not_a_member`, `membership_expired`, `delegation_inactive`, `no_capability`), which goes into the audit row only (SD-21). Under an identity context every policy raises `brain_scope_missing`, the guarded reads return nothing, and only non-successful audit rows can be written. So a missing resource, another tenant's resource and a revoked grant end in the same audited 404.
- **Who gets a scope:**

| Case | Principal the issuer may name | Scoped when |
|---|---|---|
| API | Any registered principal. The API issuer is trusted for identity (ADR-0086 D7). | The acting principal has a current membership in the KB |
| Delegated request | As its process allows; the acting principal comes from the stored delegation, never from an argument | The delegation is current, its executor is the named principal, a ceiling names the KB, and the acting principal is a current member. A delegation of another executor is ignored; an expired or revoked one gives an identity context. |
| Worker, ontology CLI | Only a principal bound to that issuer login in `issuer_principal` | As for the API |
| Operator CLI | Any registered principal for an identity context | The principal holds a current operator capability other than `execute_canonical_commit` in the KB |
| Denial after a rollback | Same principal, new transaction | Resolved again; usually an identity context |

- **Context match.** A context row counts only if pid, transaction ID, transaction start time and `session_user` all match. The table is keyed by pid and overwritten at the next bind, so it stays as small as the connection limit.
- **No other source.** No session setting, header or payload field is an authorization source. A ticket authorizes scope only, never a business action; Casbin and current restrictions still apply.
- **Lifetime.** Tickets and contexts are UNLOGGED tables, so a crash empties them. Each issue deletes a bounded batch of tickets whose transaction has finished. Backup excludes the data of both tables and restore truncates them. The start-time comparison covers a restore that did neither.
- **Secrecy.** Tokens are never logged, returned to a browser or model, or put in an outbox or request.

**Connections (SD-26).** A login role can change its own defaults, so the application sends `search_path` (`pg_catalog, public, pg_temp`) and the three timeouts itself at connection start. Startup compares the role settings, flags, memberships, schema revision and database of both connections and refuses any difference. Every pool runs `ROLLBACK` and `DISCARD ALL` when a connection comes back, and drops the connection if that fails. The drivers keep no prepared statement across checkouts.

**Worker denial.** A policy raises `brain_scope_missing` in an identity context. The worker's data engine turns that error into a permission error, so a job that lost access ends as `authorization_denied` through `close_inaccessible_job`.

**Row security of non-runtime roles.** Migrations, preflight and downgrade run as `brain_migrator` with `row_security = off`, so a filtered read is an error and never a zero count. Guard owners have explicit policies for exactly the tables marked G in the matrix. Tests prove that the extraction check, the tombstone check and the downgrade check see rows after 0022.

### Function contracts

All functions are in `brain_guard`. "Context" means the bound transaction context. A = `brain_app`, W = `brain_worker`, O = `brain_operator`, N = `brain_ontology`; AI, WI, OI, NI are their issuers; P = `brain_provisioner`. All are `SECURITY DEFINER`. The owner is `brain_scope_guard` for rows 1–5 and 52 and `brain_bootstrap_guard` for the rest. Helper functions without an executor are not listed; the test finds them and proves that no login can execute them. A test compares this table with `pg_catalog`.

| # | Function | Executed by | Principal and scope from | Returns | Locks and writes |
|---|---|---|---|---|---|
| 1 | `current_tenant()` | A W O N | Context | uuid; raises without a scope | none |
| 2 | `current_knowledge_base()` | A W O N | Context | uuid; raises without a scope | none |
| 3 | `current_actor()` | A W O N | Context | Acting principal; raises without a context | none |
| 4 | `current_executor()` | A W O N | Context | Authenticated principal; raises without a context | none |
| 5 | `current_action()` | A W O N | Context | Action of the capability locked in this transaction, or null | none |
| 6 | `issue_scope(uuid, uuid, text, uuid, uuid, uuid, integer, xid8, timestamptz)` | AI WI OI NI | Arguments: principal, delegation, resource type and ID or tenant and KB, backend, transaction, start; restricted by the table above | Token | Inserts one ticket; deletes finished tickets |
| 7 | `bind_scope(bytea)` | A W O N | Ticket | nothing | Consumes the ticket; authority rows FOR SHARE; writes the context |
| 8 | `find_identity(text, text)` | AI WI OI NI | Verified issuer and subject; WI and NI see bound principals only | Principal ID, kind, issuer, subject, status | none |
| 9 | `resolve_identity(text, text, text, timestamptz)` | AI | Verified issuer, subject and kind | As 8 | First sight: principal, alias, authority row, `principal_resolved` audit |
| 10 | `append_authentication_event(uuid, timestamptz, text, text, text, jsonb)` | AI | None; the caller is unresolved | nothing | One `authentication_event` |
| 11 | `next_dispatch_scope(uuid, text, text, integer)` | WI | Bound principal; consumer, version and generation | Tenant and KB, or no row | `dispatch_cursor` row, skipping locked ones |
| 12 | `current_policy_release()` | A W N | none | Release ID | Pointer FOR SHARE |
| 13 | `lock_authority()` | A W N | Context | Executor and acting principal with revision | Both authority rows FOR SHARE |
| 14 | `bound_delegation(uuid, boolean)` | A W N | Executor from context; another executor's delegation returns nothing | The delegation | FOR SHARE when asked |
| 15 | `scope_slices()` | A W N | Acting principal and KB from context | Unrevoked memberships in the bound KB | none |
| 16 | `lock_resource_access(text, uuid, boolean)` | A W N | Context scope | The security metadata row | FOR SHARE or FOR UPDATE |
| 17 | `register_resource_access(text, uuid, jsonb, text[], text[], jsonb, timestamptz)` | A W | Context scope and actor | nothing | Inserts one `resource_access` row and its audit. Refuses an existing key, a record that belongs to another owner, a missing record (except an artifact before its first import), an empty classification, a dependency outside the scope, and labels that do not include those of every dependency. |
| 18 | `tighten_slot(uuid, uuid[], uuid[])` | A | Context scope; needs action `execute_canonical_commit` | nothing | Slot metadata FOR UPDATE; adds restrictions only |
| 19 | `is_tombstoned(text, uuid)` | A W N | Context scope | boolean | none |
| 20 | `lock_capability(text, uuid, timestamptz)` | A O | Acting principal and scope from context; A only for `execute_canonical_commit`, O only for the others | Capability ID, revision, expiry | Capability FOR SHARE; stores its action in the context |
| 21 | `append_decision(uuid, timestamptz, text, uuid, text, boolean, text, text, integer, text, uuid, text, jsonb)` | A W N | Actor and delegate from context; a scope in the payload must match, a missing one is added; the payload must be an object; a time more than five minutes from the database clock is kept and `database_time` is added (R57) | nothing | One `authorization_decision` audit row |
| 22 | `append_event(uuid, timestamptz, text, text, uuid, text, boolean, text, text, integer, text, uuid, text, jsonb)` | A W O N | As 21 | nothing | One audit row whose type is allowed for the data role, below |
| 23 | `transaction_decisions()` | A W N | Context | Decisions this transaction wrote | none |
| 24 | `scoped_decision(uuid)` | A | Context scope | Actor, actor kind, action, resource and outcome of one decision in the KB | none |
| 25 | `review_decision_recorded(uuid)` | A | Context scope | Whether the review decision has its audit row, by its reviewer | none |
| 26 | `active_job_count()` | W | none | One integer | none |
| 27 | `close_inaccessible_job(uuid, uuid, integer, text)` | W | Executor from context must equal the job's `actor_id`; the lease must be the current one | nothing | Marks the job `failed`, releases its lease, writes its event. Used when access ended while the job ran, because no scope can be issued any more. |
| 28 | `revoke_membership(uuid, uuid, text, timestamptz)` | O | Context scope; needs action `revoke_access` | Authority revision, or null when not current | Authority row and membership FOR UPDATE; both updated; `membership_revoked` audit |
| 29 | `grant_capability(uuid, uuid, uuid, text, uuid, timestamptz, text, text)` | P | Arguments; operator is asserted | Capability ID and revision | Capability and its event |
| 30 | `revoke_capability(uuid, text, text)` | P | As 29 | As 29 | Capability FOR UPDATE; its event |
| 31 | `list_capabilities(uuid, uuid)` | P | Arguments | Capabilities of one KB | none |
| 32 | `bind_issuer_principal(text, uuid, text, text)` | P | Arguments; login is `brain_worker_issuer` (services only) or `brain_ontology_issuer` (a service or the person who releases) | nothing | `issuer_principal` row and audit |
| 33 | `unbind_issuer_principal(text, uuid, text, text)` | P | As 32 | nothing | Ends the binding; audit |
| 34 | `start_login_attempt(uuid, bytea, bytea, bytea, bytea, text, text, text, text, boolean, timestamptz, timestamptz)` | AI | none | nothing | One attempt; deletes a bounded batch of old ones |
| 35 | `consume_login_attempt(bytea, timestamptz)` | AI | State digest | The attempt, once | Marks it consumed |
| 36 | `create_session(uuid, bytea, uuid, text, text, text, bytea, text, bytea, bytea, timestamptz, timestamptz, timestamptz, timestamptz, bytea, text)` | AI | Verified login | ID of the replaced session | Session, its event, the end of the previous one |
| 37 | `find_session(bytea, timestamptz, text)` | AI | Cookie digest | That session | Ends it when past a limit |
| 38 | `get_session(uuid)` | AI | Session ID | That session | none |
| 39 | `lock_session(uuid)` | AI | Session ID | That session | FOR UPDATE until the transaction ends |
| 40 | `touch_session(uuid, timestamptz, interval, interval)` | AI | Session ID | boolean | Idle deadline |
| 41 | `renew_session(uuid, bytea, text, bytea, timestamptz, text, timestamptz)` | AI | Session ID; a live session only | nothing | Tokens and `renewed` event |
| 42 | `end_session(uuid, text, text, jsonb, text, timestamptz)` | AI | Session ID | boolean | Ends it once, with its event |
| 43 | `append_session_event(uuid, text, jsonb, text, timestamptz)` | AI | Principal from the session row | nothing | One event of a closed type |
| 44 | `principal_memberships(uuid, timestamptz)` | AI | Session or bearer principal | Current memberships with display names | none |
| 45 | `set_active_knowledge_base(uuid, uuid, uuid, text, timestamptz)` | AI | Session ID | boolean | Preference and its event |
| 46 | `begin_end_session(uuid, bytea, timestamptz)` | AI | Ended session ID | boolean | Logout state |
| 47 | `fail_end_session(uuid, timestamptz)` | AI | Ended session ID | nothing | Logout state |
| 48 | `complete_end_session(bytea, boolean, timestamptz, interval, text)` | AI | State digest | Outcome | Logout state and event |
| 49 | `sweep_end_sessions(timestamptz, interval, integer, text)` | AI | none | Count | A bounded batch, skipping locked rows; events |
| 50 | `rejection_count(text, timestamptz)` | AI | Client key | integer | none |
| 51 | `count_rejection(text, timestamptz, timestamptz)` | AI | Client key | integer | Upserts the window; purges old ones |
| 52 | `target_allows(uuid)` | A O | Target of the capability locked in this transaction | Whether it is null (whole KB) or equals the argument | none |
| 53 | `wrote_audit(uuid)` | A W | Context | Whether this transaction wrote the audit row | none |

The functions of 0021 in `public` are replaced: `brain_capability_*` by 20 and 29–31, `brain_tombstoned` by 19, `brain_tighten_slot` by 18. `brain_capability_is_extraction` becomes an internal function that no role may execute.

**Audit rules for 21 and 22.** Under an identity context both functions add the context's `denial_cause` to the payload; a caller value is dropped, and `transaction_decisions` does not return it. The actor is the acting principal; the delegate is the executor when they differ. The caller supplies neither. `audit_event_kind(data_role, event_type)` is a closed table that only a migration changes:

| Role | Event types besides `authorization_decision` |
|---|---|
| A | `review_decision_recorded`, `review_submission_refused` |
| W | `document_profile_selection`, `document_classification_declared`, `document_classification_corrected`, `document_package_declared`, `document_package_member_added`, `content_artifact_published`, `content_artifact_quarantined`, `content_artifact_repaired`, `content_artifact_verified`, `content_repair_recorded` |
| O | `operator_command` |
| N | `ontology_release_install`, `ontology_release_install_extension`, `ontology_release_report`, `ontology_release_review`, `ontology_release_activate`, `ontology_release_rollback` |

`resource_access_provisioned`, `membership_revoked`, `principal_resolved` and `issuer_principal_*` are written inside their own functions and cannot be appended.

## Worker identity and cross-tenant dispatch

**Identity.** `BRAIN_WORKER_PRINCIPAL_ID` alone no longer establishes the worker's identity. The worker holds an OIDC service credential in the 0600 file named by `BRAIN_WORKER_CREDENTIAL_FILE`. `brain_security.service_credentials` exchanges it for an access token at the configured issuer, keeps the token in memory only and renews it before expiry. The issuer adapter verifies the token exactly as the API does and resolves the principal. `BRAIN_WORKER_PRINCIPAL_ID` stays as a required cross-check: startup is refused if the two differ. The same rule covers the worker loop, `--enqueue`, the package commands and `integrity_sweep`. If the identity provider is unavailable, no ticket is issued: the worker stops claiming, and an unfinished lease expires and is retried as today.

**Job actor.** A job's `payload.actor_id` must equal the verified worker principal. The insert policy enforces it, and no runtime role may update `payload`. The commit ceiling depends on this column (R25), so a worker cannot disable another principal's commits. A stored job that names another principal goes through the existing authorization-denied path. Drain the queue before changing the worker principal.

**Dispatch.** `DocumentJobQueue.claim`, `DocumentResultImporter.run_one` and `OutboxDeliveryService.run_once` today look across all tenants, which row security forbids. Each pass becomes two steps:

1. The issuer adapter calls `brain_guard.next_dispatch_scope` with the principal and the consumer. It returns one `(tenant_id, knowledge_base_id)` or no row; never a job ID, count or payload. It considers only KBs where the principal has current active membership and the consumer has eligible work. `consumer` is `document_job`, `document_import` or an outbox consumer ID with its version and generation. Only `brain_worker_issuer` may execute it, and only for a principal bound to it.
2. The adapter issues a ticket for that scope. The existing claim, import or delivery query runs unchanged as `brain_worker`, and row security limits it to that KB.

- **Eligibility** matches the shipped queries: due `queued`/`retry` jobs, `running` jobs with an expired lease, undelivered import rows, outbox events that are due for the consumer. An event is due when it has no delivery row for that consumer, version and generation yet, or an undelivered one that is due and not leased. A due job counts only if its artifact lease is free, exactly as `claim` requires. Jobs with no attempts left count as eligible, so the scoped claim still marks them `failed` with `attempts_exhausted`.
- **Fairness:** the guard-owned `dispatch_cursor` stores the last dispatch time per principal, consumer and KB. The function picks the eligible KB dispatched longest ago (never-dispatched first, then by ID) and updates the cursor. With N eligible KBs, each is offered within N dispatches, so a busy tenant cannot starve another. Concurrent workers skip a locked cursor row.
- **Empty claim:** if another worker took the work first, the claim returns nothing and the loop asks for the next scope. After an empty claim the worker also waits a short, growing delay, up to its normal poll interval; a successful claim resets it. So no eligibility mismatch can make the loop spin.
- **Access lost while a job runs:** the denial is audited under an identity context and `close_inaccessible_job` ends the job as `failed`.
- **Order:** jobs stay oldest-first within a KB. Global oldest-first order across KBs is given up for fairness.

**Queue depth.** `DocumentJobQueue.depth` and `_admit` enforce one host-wide limit by counting all active jobs. Under row security that count would silently become per-KB. They call `brain_guard.active_job_count()` instead, which returns one integer across all KBs. Only `brain_worker` may execute it, because only worker commands enqueue; the shipped advisory lock is kept. The count never leaves the process: a caller sees only the existing "queue full" refusal. One tenant can still fill the shared queue; a per-tenant admission limit is recorded as a follow-up (SD-19).

**Scoped sessions.** `brain_persistence.runtime_scope` supplies an async factory for the API and a sync factory for the worker. Each opens a transaction only with a ticket for a named scope. Every worker database site uses it, including heartbeat, fence, finish, retry, fail, cancel and authorization reads. The SQLite unit tests use an explicit unscoped adapter that refuses to start on a PostgreSQL engine.

## Policy templates

Every table of the matrix except the control tables has ENABLE and FORCE ROW LEVEL SECURITY and these policies:

```sql
-- 1. Scope: every data role with a privilege on the table.
CREATE POLICY fact_slot_scope ON public.fact_slot TO brain_app, brain_worker
 USING (tenant_id = (SELECT brain_guard.current_tenant())
    AND knowledge_base_id = (SELECT brain_guard.current_knowledge_base()))
 WITH CHECK (tenant_id = (SELECT brain_guard.current_tenant())
    AND knowledge_base_id = (SELECT brain_guard.current_knowledge_base()));
-- 2. Extra insert conditions from the matrix, as RESTRICTIVE policies.
CREATE POLICY commit_attempt_actor ON public.commit_attempt AS RESTRICTIVE FOR INSERT
 TO brain_app WITH CHECK (principal_id = (SELECT brain_guard.current_actor()));
-- 3. Guard access, only for tables marked G.
CREATE POLICY operator_capability_guard ON public.operator_capability
 TO brain_bootstrap_guard USING (true) WITH CHECK (true);
```

The scalar subselects make each context function run once per statement. A parent-owned row resolves its owner through its exact immutable parent key. Tenant-only rows compare the tenant; `entity_identity` also needs an `entity_knowledge_base` row in the bound KB. The job tables store native `uuid` values since 0005 and compare them as such. `content_artifact_state_event`, `content_repair_record` and `content_table_cell_block` have their own owner columns. Context functions are `STABLE`, not parallel safe and never `IMMUTABLE`.

## Privilege matrix

S = SELECT, I = INSERT, U(columns) = column UPDATE. L = `UPDATE (id)`, which PostgreSQL requires for a row lock (FOR SHARE or FOR UPDATE); every table with L has the trigger `brain_f0018_lock_only`, which refuses any change of `id`. "-" = no privilege. G marks guard-owner access: r = read, w = write. Issuers, `brain_provisioner` and PUBLIC have no privilege on any table. The matrix comes from recording every statement of the engine and neuron suites by process, then keeping what a shipped process needs. Library services that no process runs yet (assertion admission, fact-slot resolution, date selection) get no write privilege; the feature that wires them adds it in its own reviewed migration.

| Tables | `brain_app` | `brain_worker` | `brain_operator` | `brain_ontology` | G |
|---|---|---|---|---|---|
| `assertion` | S I L | S I, only machine extractions | S | - | r |
| `assertion_evidence` | S I L | S I | - | - | r |
| `assertion_semantics` | S I | S | - | S | - |
| `assertion_document_reference`, `assertion_name_claim` | S | - | - | - | - |
| `semantic_interpretation_run` | S L | S I | - | - | - |
| `learning_candidate_reservation`, `review_submission_attempt` | S I L | - | - | - | - |
| `review_batch` | S I | - | - | - | - |
| `review_item` | S I U(status) | S I, only open import tasks | - | - | r |
| `review_decision` | S I L | - | - | - | r |
| `content_artifact` | S L | S I U(publication_state, artifact_contract_version, recipe_sha256, manifest_sha256) | S | - | r |
| `content_block`, `content_table`, `content_table_cell`, `content_table_cell_block` | S | S I | - | - | - |
| `content_artifact_state_event`, `content_repair_record` | - | S I | - | - | - |
| `source_document`, `document_version` | S L | S I | S | - | - |
| `document_date_candidate`, `document_date_selection` | S | S | - | - | - |
| `document_classification`, `document_profile_selection`, `document_package_member`, `package_completeness_result` | S | S I | - | - | - |
| `document_package` | S L | S I L | - | - | r |
| `document_profile` | S | S | - | S I | - |
| `document_job` | - | S I U(state, attempt, generation, available_at, leased_until, result_ref) | - | - | r w |
| `document_artifact_lease` | - | S I U(job_id, generation, leased_until) | - | - | r w |
| `document_job_event` | - | S I | - | - | w |
| `document_job_outbox` | - | S I U(delivered_at) | - | - | r |
| `ontology_release`, `ontology_release_selection`, `ontology_term` | S | S | - | S I | - |
| `ontology_module_version`, `ontology_release_module`, `ontology_change_record`, `ontology_impact_report`, `ontology_release_review` | - | - | - | S I | - |
| `fact_slot` | S L | - | S | S | r |
| `fact_slot_qualifier` | S | - | - | - | - |
| `entity_identity`, `entity_knowledge_base` | S | - | - | - | - |
| `canonical_commit` | S I | S | S I | - | r |
| `canonical_fact_version` | S I U(recorded) | - | S | - | r |
| `canonical_fact_change` | S I L | - | - | - | - |
| `outbox_event` | S I | S | S I | - | r |
| `commit_attempt`, `commit_attempt_event`, `commit_referral_event`, `derivation_record`, `derivation_input` | S I | - | - | - | r on `derivation_record` and `derivation_input` |
| `commit_source_basis`, `commit_review_referral_assertion` | S I | - | - | - | r on `commit_review_referral_assertion` |
| `commit_review_referral` | S I U(review_item_id) | - | - | - | r |
| `source_authority_release`, `source_authority_selection`, `source_attestation`, `source_attestation_event`, `commit_context` | S | - | S I | - | - |
| `lifecycle_record` | S I | - | S I | - | - |
| `source_tombstone` | - | - | S I | - | r |
| `operator_command` | - | - | S I | - | - |
| `outbox_delivery` | - | S I U(attempts, fence, lease_owner, lease_expires_at, next_attempt_at, last_reason, delivered_at) | - | - | r |
| `outbox_delivery_attempt`, `projection_receipt` | - | S I | - | - | - |
| `resource_access` | S | S | - | S | r w |
| `knowledge_base` | S | S | S | S | r |
| `tenant`, `workspace` | - | - | - | - | r |
| `membership` | - | - | S | - | r w |
| `operator_capability`, `operator_capability_event` | - | - | - | - | r w |
| `audit_event`, `authentication_event`, `principal`, `principal_authority`, `external_identity`, `delegation`, `policy_release`, `policy_release_pointer`, `browser_login_attempt`, `browser_session`, `session_event`, `credential_rejection_window` | - | - | - | - | r w as the functions need |
| `brain_guard.*` control tables | - | - | - | - | guard owners only |
| `alembic_version` | S | S | S | S | - |

**Extra insert conditions**

| Table and role | Condition |
|---|---|
| Every actor column of an inserted row: `commit_attempt.principal_id`, `commit_review_referral.principal_id`, `review_decision.reviewer_principal_id`, `review_submission_attempt.reviewer_principal_id`, `learning_candidate_reservation.reviewer_principal_id`, `review_batch.assembling_principal_id`, `lifecycle_record.actor_principal_id`, `operator_command.actor_principal_id`, `approved_by` and `actor_principal_id` of the source-policy, attestation and context tables, `declared_by`, `added_by`, `created_by`, `installed_by`, `generated_by` and `reviewer_principal_id` of the document and ontology tables | equals `current_actor()` |
| `canonical_fact_version` (also UPDATE), `canonical_fact_change`, `commit_source_basis`, `derivation_record`, `derivation_input`; `canonical_commit`, `outbox_event` and `lifecycle_record` by A | `current_action()` is `execute_canonical_commit` |
| `lifecycle_record` by A | type `CANONICAL_RETRACTED` |
| `lifecycle_record` by O | type matches the locked action: `withdraw_source`, `revoke_access` or `record_deletion` |
| `source_tombstone` by O | locked action `record_deletion` |
| `source_authority_release`; `source_authority_selection`; `source_attestation`; `source_attestation_event`; `commit_context` by O | locked action `release_source_policy`; `activate_source_policy`; `attest_source`; `attest_source` or `revoke_attestation`; `bind_commit_context` |
| `canonical_commit`, `outbox_event`, `operator_command` by O | some operator action is locked |
| `assertion` by W | origin `MACHINE_EXTRACTION`, version 1, `run_id` set, `original_assertion_id` null (SD-22) |
| `review_item` by W | type `PROVENANCE_CORRECTION` or `EXTRACTION_CORRECTION`, status `open`, `review_batch_id` null (SD-22) |
| `commit_attempt_event` by A, `content_artifact_state_event` by W | `wrote_audit(audit_event_id)`, because `audit_event` has no tenant column (SD-23) |
| `document_job` by W | `payload.actor_id` equals `current_executor()` |
| `outbox_delivery`, `projection_receipt`, `operator_command` | the composite key `(event_id, commit_id)` of 0021 ties the event to the row's own commit, and the commit to its owner (SD-12) |

**Capability targets (SD-20).** `lock_capability` stores the action and target of the locked capability, and a second lock in the transaction cannot widen the first. Each operator condition above also requires `target_allows` of the row's own target: the tombstone's `target_id`, the policy of a release or selection, the document version of an attestation or withdrawal, the attestation of a revocation, the slot of a context or fact version, the grant of a revocation. Activating a policy that replaces the release of another policy needs a whole-KB capability. A deferred trigger refuses an `AUTHORIZED_DELETION` record without a tombstone, so its targets are always checked.

All conditions are `RESTRICTIVE` and use `WITH CHECK` only. A `USING` clause would hide rows from row locks.

Two entries need a reason. The worker inserts `review_item` rows because the shipped importer opens one review task per proposed assertion; it cannot update them, decide them or open a referral. The operator reads `membership` in its KB because `ACCESS_REVOKED` names a membership of that KB.

Referential-integrity checks bypass row security by design. So every cross-table reference that a runtime role can write carries the composite owner key or the event and commit pair above. 0022 adds the key to `semantic_interpretation_run.document_profile_selection_id`, `content_artifact_state_event.repair_record_id` and `content_repair_record.resolves_id` (SD-23). The other references are on the reviewed exception list in `test_f0018_runtime_roles.py`, each with its reason; a new single-column reference fails that test.

The migration ledger `alembic_version`, PostgreSQL system catalogs and extension-owned schemas (including ag_catalog) are control/extension metadata, not tenant semantic tables. Runtime has no DDL or raw extension graph write grant. Catalog comparison excludes only this explicit set; any other unclassified relation blocks cutover.

## Existing-table inventory

Every `RLS-*` case proves authorized own-scope read/write and zero cross-tenant/KB rows/writes under each data role that the matrix gives a privilege, and refusal for the others, plus missing context and pool reuse. `BOOT-*` cases prove allowed fixed-function operation, wrong-principal denial and absence of direct runtime SELECT/INSERT/UPDATE grants. A table absent from the catalog is an invocation/schema error rather than a passing test.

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
| `membership` | `models.py` | Owner RLS; written by functions only | tenant_id + knowledge_base_id | `RLS-membership` |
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
| `resource_access` | `models.py` | Owner RLS; written by functions only | tenant_id + knowledge_base_id | `RLS-resource_access` |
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
3. **0022_f0018_runtime_isolation.py** preflight: enumerate pg_catalog tables, extensions, owners, column privileges, functions, triggers and current connection identities. Compare the complete inventory; abort with counts/IDs on unknown ownership/table or incompatible privilege, never repair data/provenance silently. Install narrow guard functions/roles/ticket tables, both RLS predicates and restrictive grants. It moves ownership to `brain_owner`, gives the older trigger functions a fixed path and adds the `id` guard for L grants. The migration runs only as the offline migrator with `row_security = off`; the first run needs an administrator, because it creates the roles.
4. **DevOps cutover:** inject separate app, worker, operator, ontology, provisioner and migration DSNs, and one issuer DSN per process, through the existing secret mechanism. Replace all administrative fallback defaults in API/outbox/queue/submitter/ontology CLI composition and CI. Startup verifies on each pool: the expected login, its flags and memberships, no TEMPORARY privilege, the issuer that matches the data role, owners, guards, FORCE RLS, policies and migration head. Runtime configuration does not include migrator/owner credentials. Public configuration contains role/connection purpose names only.
5. Run the actual-role matrix and all affected consumer regressions in isolated local/CI PostgreSQL. At G0 expand the inventory for any new table introduced since 0020 before writing migration code. Existing data IDs/payloads/valid-recorded history must compare equal before/after upgrade.
6. Safe downgrade is a refusal after any F0018 semantic row or role cutover exists; no downgrade may disable isolation or discard audit. Empty pre-cutover schemas can reverse 0021 after explicit preflight. Operational rollback uses the prior compatible binary with the guarded schema and read-only maintenance if needed; never restore superuser runtime access. Production host and restore reapplication qualification remain F0026.

### Connection inventory

Found by searching the product for engine construction, DSN settings and `psql` use on 2026-12-28. Feature G0 repeats the search and stops on an unlisted owner.

| Connection owner | Role after cutover | Implementer |
|---|---|---|
| `engine/apps/api` (`config.py`, `deps.py`, `app.py`) | `brain_app`, plus `brain_app_issuer` | Backend |
| `engine/packages/brain-ontology/.../runtime.py` (release CLI) | `brain_ontology`, plus `brain_ontology_issuer`; administrative default removed | Backend |
| `engine/apps/worker/.../outbox_projector.py` | `brain_worker`, plus `brain_worker_issuer` | Backend |
| `engine/apps/worker` content access, publication, submission lock, document delivery; `brain-jobs/queue.py`; `brain-persistence/content_operations.py` | Scoped sessions supplied by the caller | Backend |
| `neuron/packages/brain-ingestion/.../worker_cli.py` | `brain_worker`, plus `brain_worker_issuer` | AI Engineer |
| `neuron/packages/brain-ingestion/.../submission.py` | Scoped sessions; no raw engine | AI Engineer |
| `neuron/packages/brain-ingestion/.../integrity_sweep.py` | `brain_worker`, plus `brain_worker_issuer`; one KB per run as today. The global `reconcile` action takes a table lock across all tenants, so it moves to offline administration as `brain_migrator`. | AI Engineer |
| `brain_commits.operator_cli` | `brain_operator`, plus `brain_operator_issuer` | Backend |
| `scripts/ops/provision_capability.py` | `brain_provisioner` | Backend builds, DevOps runs |
| `engine/migrations/env.py` | `brain_migrator` through `BRAIN_MIGRATION_DATABASE_URL` | DevOps |
| `scripts/dev/provision_delegation.py`, `reconcile_authx.py`, `revoke_membership.py`, `seed_restore_drill_fixture.py`, `scripts/e2e/seed.py` | Offline administration: `brain_migrator`; never a runtime container | DevOps |
| `scripts/ops/backup.sh`, `restore.sh`, `verify_content.py` | Existing `BRAIN_OPS_DATABASE_URL`, kept separate from runtime; F0026 owns its requalification | DevOps |
| `neuron/benchmarks/f0005_qualification.py` | Test-only throwaway schema; not a runtime path | AI Engineer |

Each process has its own issuer login and never another process's. `BRAIN_DATABASE_URL` keeps its name and means the `brain_app` connection. `BRAIN_WORKER_DATABASE_URL` keeps its name and means `brain_worker`. Startup fails if either connects as an owner, superuser or BYPASSRLS role.

## Sensitive derived/lifecycle access

RLS supplies structural tenant/KB defense; it does not replace current parent/classification/source and full dependency checks. Tombstones and current access revocations, but not source withdrawals, participate in shared ResourceEnvelope hydration for fact, content, review, provenance, document/profile and commit-replay paths. A restricted dependency refuses the entire result. No cache in this release stores grants or protected result payloads; no declassification exception is introduced. AGE/vector enforcement is explicitly future work.
