# F0018 Security design re-review: gate for step 5c (migration 0022)

- **Reviewer role:** Security (`security`), independent. The reviewer wrote none of the design or code.
- **Date:** 2026-12-28
- **Scope:** the amended isolation design, and the fixes for the shipped-code findings of `security-design-review.md` (the first report, unchanged).
- **Method:** reading only. No test, database or container was run. Where this report says a finding is fixed, the code and its test were read; the test was not executed by this reviewer. Nothing about roles, row security or guard functions has been proved, because 0022 does not exist.

Verdict: PASS

## What the verdict means

0022 code may start. The design defects that blocked it (SD-01 to SD-04 and SD-06 to SD-09) are resolved in the design.

This is not F0018 Security signoff. Three new medium findings (SD-20, SD-21, SD-22) and the lower ones (SD-23 to SD-27) are binding conditions. SD-20, SD-21, SD-22 and SD-25 change what 0022 encodes, so `database-boundaries.md` must be updated in the same change as the 0022 code that implements them. No further design review is needed before coding. Security reviews the finished 0022 and its test results before signoff and before any role cutover.

Short names: [DB] = `planning-mds/features/F0018-canonical-commit-service-and-action-authorization/database-boundaries.md`, [0021] = `engine/migrations/versions/0021_f0018_commit_governance.py`, [0008] = `0008_f0004_content_contract.sql` in the same folder, [CO] = `engine/packages/brain-persistence/src/brain_persistence/content_operations.py`.

## Status of SD-01 to SD-19

"Closed in design" means the text is right and 0022 must still prove it.

| ID | Status | Evidence and what remains |
|---|---|---|
| SD-01 | Closed in design | One issuer login per data role (DB:19). The data role comes from `session_user` (DB:34). Worker and ontology issuers serve only principals bound offline (DB:47). The operator issuer gives a scope only to holders of a current capability (DB:48). ADR-0086 decision 7 names the API issuer as trusted. Residual risks are listed below |
| SD-02 | Closed in design | 51 function contracts with executor, principal source, result and locks (DB:60-118). Audit types are a closed list per role (DB:120-129). Gaps: SD-21, SD-24 |
| SD-03 | Closed in design | Table-by-role matrix and action-bound insert conditions (DB:173-239). No data role writes `membership`, `operator_capability` or audit tables directly. Gaps: SD-20, SD-22, SD-23, SD-24 |
| SD-04 | Closed in design | TEMPORARY is revoked, function paths end in `pg_temp`, older trigger functions get a fixed path in 0022, and pooled connections are reset. 0021 already uses the safe path (0021:36). Gap: SD-26 |
| SD-05 | **Fixed** | `_target` in `commands.py` returns the target of a single tombstone. Several tombstones need a whole-KB capability. `test_f0018_dependencies_lifecycle.py:433-453` covers a disguised record ID, two tombstones and the allowed case. The database does not yet enforce the target: SD-20 |
| SD-06 | Closed in design | The cases for denial, delegation and operators are defined (DB:43-49). Unknown and foreign resources give the same audited 404. Gap: SD-21 |
| SD-07 | Closed in design | Transaction start time is compared; the control tables are unlogged, emptied on restore and left out of backups (DB:51-53) |
| SD-08 | Closed in design | The migrator runs with `row_security = off`, so a hidden row is an error and not a zero count. Guard policies are explicit (DB:58, DB:353). The 0021 downgrade must run under the same setting |
| SD-09 | Closed in design | Eligibility includes the artifact lease, and empty claims back off (DB:142-144) |
| SD-10 | **Fixed** | Advisory lock and `capability_already_active` (0021:616-625), tested. A whole-KB grant and a narrowed grant may still coexist, by design |
| SD-11 | **Open in code**, closed in design | The insert policy requires `payload.actor_id = current_executor()` and no role may update the payload (DB:135, DB:238). The supporting index exists (0021:45). 0022 closes it |
| SD-12 | **Fixed**, one test missing | Composite key `(event_id, commit_id)` on delivery, receipt and command rows (0021:40-43). `test_f0018_delivery.py:282-307` covers delivery and receipt. A negative test for `operator_command` is required |
| SD-13 | **Fixed** | The function refuses more than 90 days (0021:595), tested with 91. Value decided below |
| SD-14 | **Fixed** | The event stores `session_login`, `client_address` and database time (0021:327-330, 633-634, 658-660), tested |
| SD-15 | Closed in design | Role timeouts and a termination runbook (DB:29) |
| SD-16 | Mostly closed in design | No passwords, and preflight checks flags, memberships and settings (DB:26-29). PUBLIC can still connect to the *other* databases of the cluster, including the identity provider's. 0022 cannot fix that; DevOps must (condition 19) |
| SD-17 | **Fixed** | Trace ID is bounded. Credential files are opened without following links, and owner and mode are checked on the same descriptor. Tested |
| SD-18 | Closed in design | Events without a delivery row are eligible (DB:142) |
| SD-19 | Accepted | Only `brain_worker` may read the count, and it never leaves the process. A per-tenant admission limit is a recorded follow-up |

## New findings

### SD-20 (medium): the database does not enforce the target of a capability

`lock_capability` takes the target as an argument, and the policies compare only `current_action()` (DB:234-237). SD-05 is therefore fixed only in Python. Someone who controls the operator process, with a `record_deletion` capability narrowed to record X, can lock it for X and insert a tombstone for Y in the same KB.

**Required:** `lock_capability` stores the locked capability's own target in the context (null means the whole KB). The insert conditions for `source_tombstone`, `lifecycle_record`, `source_attestation`, `source_attestation_event`, `source_authority_release`, `source_authority_selection` and `commit_context` accept a row only if that target is null or matches the row's target. `revoke_membership` makes the same check. A second lock in one transaction must not widen the first. If a table's target cannot be compared, only a whole-KB capability may write it.

### SD-21 (medium): an identity context loses the reason for a denial

With no scope, the evaluator cannot load the resource, so every such denial is recorded as `missing_attributes` (`evaluation.py:196-214`). Today the audit separates no membership, expired membership and scope denied. Security needs that difference to detect probing across tenants.

**Required:** `issue_scope` stores one closed cause code in the ticket: `resource_unknown`, `not_a_member`, `membership_expired`, `delegation_inactive` or `no_capability`. `append_decision` and `append_event` copy it from the context into the audit payload; the caller cannot supply or change it. The code is not returned to the process, not in errors, and not visible through `transaction_decisions()`, because it would reveal that a foreign resource exists. The audit row does not store the other tenant's ID; the resource ID already there is enough to investigate.

### SD-22 (medium): the worker's insert rights on assertions and review tasks are too wide

The matrix lets `brain_worker` insert any `assertion`, and any `review_item` except `COMMIT_REFERRAL`. A compromised worker could insert an assertion with origin `HUMAN_REVIEW`, so machine output would look like a person's correction. The shipped importer needs far less (`document_delivery.py:432-447`, `478-493`).

**Required:** restrictive insert conditions that list what is allowed, not what is forbidden:

- `assertion`: origin `MACHINE_EXTRACTION`, version 1, `run_id` set, `original_assertion_id` null.
- `review_item`: type `PROVENANCE_CORRECTION` or `EXTRACTION_CORRECTION`, status `open`, `review_batch_id` null.

### SD-23 (low): some writable references have no owner key

DB:243 says every cross-table reference a runtime role can write carries the composite owner key. Migration 0006 supplies it for the older chains, but these references are single-column:

| Reference | Writer | Source |
|---|---|---|
| `semantic_interpretation_run.document_profile_selection_id` | worker | `0020_f0014_document_profiles.py:234-235` |
| `content_artifact_state_event.repair_record_id` | worker | 0008:278-279 |
| `content_repair_record.resolves_id` | worker | 0008:269 |
| `audit_event_id` on `commit_attempt_event` and `content_artifact_state_event`; `authorization_audit_event_id` on two 0008 tables | app or worker | 0021:261; 0008:131, 179, 242 |

Foreign-key checks bypass row security, so such a row can point into another tenant and reveal whether an ID exists. IDs are random, which keeps the severity low.

**Required:** add composite keys for the first three. `audit_event` has no tenant column, so for audit references require that the current transaction wrote the audit row, or that a guard function confirms its scope. Correct DB:243. A `pg_catalog` test lists every foreign key on a runtime-writable table and fails on any that is neither composite nor on a reviewed exception list. My search covered migration text and may have missed forms that the catalog test will find.

### SD-24 (low, fails closed): the matrix does not cover the integrity sweep, backfill and repair

These are shipped worker commands that stay with `brain_worker` (DB inventory), and they would stop working after cutover:

- They emit `content_artifact_verified` and `content_artifact_repaired` (CO:294-303). The worker's audit list has neither.
- Backfill sets `recipe_sha256` and `manifest_sha256` when they are null (CO, `inspect_artifact`). The worker has UPDATE on neither.

**Required:** add the two event types and the two columns. The existing trigger already refuses to change either hash once set (0008:316-317); a test must prove it as `brain_worker`. Cover sweep, backfill and repair in `test_f0018_worker_scope.py`. The danger is an improvised broad grant when this fails late.

### SD-25 (low): one issuer can block another's tickets

Tickets are unique on backend and transaction only (DB:39). A compromised worker issuer can insert tickets for `brain_app` backends and transactions, and so block API requests.

**Required:** include the data role in the unique key, so an issuer can only collide with its own data role.

### SD-26 (low): a login role can change its own defaults

PostgreSQL lets a role change its own settings and password. `RESET ALL` returns to the role's defaults, so a changed default survives the pool reset. Prepared statements also survive `RESET ALL`.

**Required:** the application sends `search_path` and the timeouts explicitly at connection start. Startup also refuses unexpected role-level settings; DB:354 lists only flags and memberships. The pool reset also clears prepared statements, or uses `DISCARD ALL` with a compatible driver configuration.

### SD-27 (low, not a security hole): the outbox projector does not match the repository

`engine/apps/worker/src/brain_worker/outbox_projector.py:8` imports `SqlAlchemyOutboxReader`, but a search of `engine/` and `neuron/` finds no definition. As read, the process cannot start. It also keeps the administrative default URL (lines 16-19). The plan already assigns this file to step 5a.

**Required:** finish it in 5a, before cutover, with no fallback URL.

## Answers to the six points

1. **Is the matrix reliable, given incomplete recording?** The `brain_worker` column is not yet complete or tight enough. I compared that column by reading with the shipped importer, queue, submission, package, publication, content-access, sweep and delivery code; I did not repeat that comparison for every row of the other three columns, so condition 1 and the real-login test runs carry that proof. It is too wide in SD-22 and too narrow in SD-24. Row locks on `document_package`, `content_artifact`, the job tables and `outbox_delivery` are covered. The neuron suites must run fully as real `brain_worker` logins before cutover; any added grant needs Security review.
2. **May the worker insert `review_item`?** Yes, with the SD-22 conditions. The importer opens one task per proposed assertion, and the worker cannot update, decide or refer it. Without those conditions, no.
3. **Are the L grants acceptable?** Yes. PostgreSQL needs UPDATE on at least one column for a row lock. `UPDATE (id)` with a refusing trigger gives nothing else. Test every L table, both the lock and the refused change.
4. **May the API issuer name any principal?** Yes, as a declared trusted component. The API verifies the token, and the database cannot. Whoever fully controls the API process can act as any principal, with `brain_app` rights. This is an accepted residual risk for v0.1.
5. **Maximum capability lifetime:** **90 days is confirmed as the hard limit for v0.1.** In addition, approvals for `record_deletion` and `revoke_access` should normally last 7 days or less; a longer one needs a written reason in the approval reference. This second rule is a procedure, not a database check. Raising the limit needs Security approval and a migration.
6. **Does an identity context lose necessary audit detail?** Yes. See SD-21.

## Residual risks accepted for v0.1

- The API issuer can name any principal (point 4).
- Someone who controls the operator host can name another operator who holds a current capability. They can also write unsuccessful audit rows under any registered principal through an identity context.
- Someone who controls the ontology CLI host can bypass the Casbin check in the process, but only for the bound principals and with `brain_ontology` rights.
- A compromised worker can act in every KB where its principal is a member. Give that principal only the memberships it needs.
- One tenant can fill the shared job queue (SD-19).
- One person may provision and use a capability, as answered in the first report. Two-person control is required before production.

## Conditions for 0022

These replace the list in the first report. Its condition 1 is met.

1. A test compares the function contract table and the matrix with `pg_catalog` exactly: grants, column grants, executors, owners, policies and role memberships. Any extra or missing item fails.
2. Every `SECURITY DEFINER` function has a NOLOGIN guard owner, a fixed path ending in `pg_temp`, qualified names and no dynamic SQL. The test enumerates all of them, including extension schemas. Guard owners hold only the rights their functions need.
3. PUBLIC has no `EXECUTE` on any application function, now or later. Revoke it in the transaction that creates the function, and set `ALTER DEFAULT PRIVILEGES` globally for each creating role.
4. `bind_scope` takes the caller from `session_user`, checks backend, full transaction ID and start time, consumes the ticket atomically, and rechecks principal status, revision, membership validity and expiry.
5. A transaction binds once. A second bind is refused, including after a savepoint rollback. Ticket uniqueness includes the data role (SD-25).
6. Context functions are `STABLE`, not parallel safe, never `IMMUTABLE`, and raise one sanitized error without a scope.
7. All four issuer and data role pairs are tested. An issuer cannot create tickets for another data role. The worker and ontology issuers cannot name an unbound principal, create an identity or call a browser-session function. The operator issuer gives no scope without a current capability.
8. `bind_issuer_principal` accepts only an active service principal and only the two issuer logins in contract 32.
9. A data role that calls any function with another principal, tenant or KB is refused without disclosure, lock or audit row under a false actor. `scoped_decision` proves the KB of the decision even though `audit_event` has no tenant column.
10. The context stores the capability target and the insert conditions enforce it (SD-20). Test a capability for X used on Y for each operator action.
11. Denials under an identity context carry the closed cause code in the audit row only (SD-21). Denied, revoked-mid-request, delegated and operator requests each leave exactly one correct audit record. A missing resource and another tenant's resource give the same 404.
12. The worker insert conditions on `assertion` and `review_item` are positive lists, with negative tests (SD-22).
13. Every writable reference is owner-bound or on the reviewed exception list (SD-23). Cross-tenant references are refused for delivery, receipt and `operator_command` rows (SD-12).
14. Job `actor_id` equals the bound executor in the database, and no runtime role can change a payload (SD-11).
15. Sweep, backfill and repair work as `brain_worker` with only the SD-24 additions.
16. Runtime roles cannot create temporary tables. A pooled backend left with a changed `search_path`, held cursor, advisory lock or prepared statement is clean or discarded at the next checkout. Role-level settings are checked at startup (SD-26).
17. The trigger functions of 0007 to 0020 have fixed paths, and shadowing tests fail to bypass them.
18. Owner, migrator and guard visibility under FORCE row security is tested. Preflight and both downgrades raise an error instead of counting zero. The extraction and tombstone checks are proved under the real roles.
19. Preflight refuses an existing role with wrong flags, memberships or settings. Startup refuses swapped, owner, superuser or `BYPASSRLS` credentials on each pool. DevOps revokes PUBLIC `CONNECT` on the other databases of the cluster, or proves that no F0018 login can connect to them (SD-16).
20. Dispatch returns only tenant and KB. Tests cover two tenants progressing, an artifact-lease conflict without spinning, revoked and expired membership, concurrent first dispatch, and events with no delivery row.
21. Ticket and context tables have bounded cleanup, and are excluded or emptied on restore.
22. The condition that ties `canonical_fact_version` updates to the commit action uses `WITH CHECK` only. A `USING` clause would silently hide rows from row locks. Every L table is tested for the lock and for the refused `id` change.
23. `close_inaccessible_job` accepts only a closed list of reasons. `register_resource_access` refuses an existing key, so the adapter compares first and keeps the shipped repeat-safe behavior.
24. Tokens and passwords never appear in logs, errors, migrations or evidence. 0022 creates login roles without passwords.
25. All isolation proofs use real logins for each role. `SET ROLE` from an administrator session does not count.
26. The outbox projector starts and runs as `brain_worker` with no fallback URL (SD-27).

## Open findings

| Severity | Open |
|---|---|
| High | none |
| Medium | SD-11 (code), SD-20, SD-21, SD-22 |
| Low | SD-12 (one missing test), SD-16 (other databases), SD-23, SD-24, SD-25, SD-26, SD-27 |

The "closed in design" findings stay open for signoff until the 0022 tests prove them.
