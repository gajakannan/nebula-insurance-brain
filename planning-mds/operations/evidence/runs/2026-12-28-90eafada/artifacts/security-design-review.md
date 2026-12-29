# F0018 Security design review: gate for step 5c (migration 0022)

- **Reviewer role:** Security (`security`), independent. The reviewer wrote none of the design or code.
- **Date:** 2026-12-28
- **Scope:** the four trust boundaries in `planning-mds/security/authorization-review.md`, F0018 section.
- **Method:** reading only. No database, container or test was run. PostgreSQL behavior is stated from its documented semantics; the 0022 tests must prove it.

Verdict: FAIL

## Summary

The core ticket idea is sound. A random single-use token, stored as a digest and bound to login role, backend and full transaction ID, with guard-owned context and no trusted setting, stops an ordinary data-role session from naming a tenant.

Three gaps around it would let that guarantee fail, and each changes the role list, function contracts or grants that 0022 encodes:

1. One issuer credential is shared by the API, the document worker and the operator CLI. The database cannot check the OIDC token, so that credential can act as **any** principal (SD-01).
2. The design does not say which role may execute which function, how each function binds its principal, or which role may write which table (SD-02, SD-03).
3. Data roles can still create temporary tables, which shadow real tables in a pooled backend (SD-04).

These need a short design amendment, not a redesign. Re-review can be limited to the changed sections. SD-05 is a defect in shipped operator code, not a blocker for starting 0022, but it must be fixed before F0018 Security signoff.

## Files reviewed

Short names used below are in brackets.

- `planning-mds/security/authorization-review.md`
- `planning-mds/architecture/decisions/ADR-0086-authorized-canonical-orchestration-and-runtime-isolation.md` [ADR-0086]
- `planning-mds/features/F0018-canonical-commit-service-and-action-authorization/`: `database-boundaries.md` [DB], `commit-design.md` [CD] (lines 100-280), `feature-assembly-plan.md` [AP], `F0018-S0008-*.md` (lines 1-60), `F0018-S0009-*.md`
- `engine/packages/brain-commits/src/brain_commits/`: `commands.py`, `operator_cli.py`, `lifecycle.py`
- `engine/packages/brain-persistence/src/brain_persistence/`: `operator_capabilities.py`, `operator_commands.py`, `operator_runtime.py`, `authx.py`, `identity.py`, `session.py`; relevant parts of `grants.py`, `tenancy.py`, `commits.py`, `commit_delivery.py`, `browser_session_models.py`
- `engine/packages/brain-security/src/brain_security/`: `execution.py` (lines 1-634), `principals.py`; `evaluation.py` by search
- `engine/packages/brain-jobs/src/brain_jobs/queue.py` (lines 1-520), `engine/apps/api/src/brain_api/deps.py` (lines 1-260)
- `scripts/ops/provision_capability.py`; `scripts/dev/provision_delegation.py` (lines 1-60)
- `engine/migrations/versions/0021_f0018_commit_governance.py` [0021]: capability, delivery and command tables, all functions, triggers, downgrade; trigger functions in 0007, 0008, 0011, 0012 and 0014
- `engine/tests/integration/test_f0018_operator.py`, `docker-compose.yml`

## Findings: design defects to fix before 0022 code

### SD-01 (high): the shared issuer credential can act as any principal

- **Evidence:** one role, `brain_scope_issuer`, serves every process (DB:9, DB:11, DB:176-183, DB:190). The adapter verifies the token in the process (DB:19); no function receives or can verify it. `next_dispatch_scope(principal_id, consumer)` takes the principal as an argument (DB:25). The threat model assumes a compromised worker reaches only "every KB in which that principal is a member" (`authorization-review.md:63`).
- **Attack:** a malicious document gains code execution in the worker process, outside the credential-free conversion child. The attacker reads the issuer DSN and calls the functions directly with another principal's ID. `issue_scope` finds that principal's real grants and issues a ticket. The attacker binds it on a `brain_worker` session and moves through every tenant that has any member. The same role can call `resolve_verified_identity` and the browser-session functions, so it can also reach session rows, which hold `token_ciphertext` (`browser_session_models.py:81`). The operator CLI has the same problem: whoever runs it controls the process and the DSN, so the token check is advisory to them.
- **Required change:**
  1. Use separate issuer logins for API, worker and operator. Each gets only the functions its process needs. Only the API issuer gets browser-session and self-provisioning functions.
  2. Derive the target data role from the issuer's `session_user`. It is never an argument.
  3. Hold a guard-owned binding from issuer login to allowed principals, written only offline. The worker issuer may name only the registered worker principal. The operator issuer may name only a principal with a current operator capability in that KB.
  4. State in ADR-0086 decision 7 that the **API** issuer remains fully trusted. Correct question 3 and the spoofing row in the threat model.

### SD-02 (high): no contract says who may execute each function or how it binds its principal

- **Evidence:** DB:15 lists names, groups several as "BFF session operations" and "rejection-window operations", and requires "verified-principal or verified-session binding" without saying how. DB:11 gives bootstrap functions to the issuer. But authority locks must be held in the *data* transaction until the effect commits (`execution.py:18-20`, `authx.py:157-175`), and audit must be atomic with the effect, so data roles must execute some of them too.
- **Attacks if this is left to the implementer:**
  - `brain_app` runs `load_current_authority(<any principal>)` and reads memberships in every tenant.
  - `brain_app` runs `append_authorization_decision` with a forged actor.
  - `brain_capability_lock` already takes a free `p_principal`, tenant and KB (0021:649-664). As `SECURITY DEFINER` it would reveal and lock any tenant's capability rows.
  - `brain_tighten_slot` takes a free slot, tenant and KB (0021:720-742) with the same result on `resource_access`.
- **The list is also incomplete.** At least these shipped runtime paths have no function:
  - Generic audit writes: `fact_slots.py:290`, `content_repository.py:205`, `repositories.py:153`, `ontology_releases.py:737`, `brain_documents/audit.py:30`, `tenancy.py:61`, `operator_commands.py:564`.
  - The operator's `ACCESS_REVOKED`, which updates `principal_authority` (`operator_commands.py:319-346`, `grants.py:139-153`), a function-only table.
  - `active_job_count`, `brain_tombstoned` and `brain_tighten_slot` have no stated owner or security mode after 0022.
- **Required change:** add a table with one row per function: exact signature, owner, `DEFINER` or `INVOKER`, executing roles, source of the principal and scope, columns returned, rows locked, audit written. Rules:
  - A function callable by a data role takes principal and scope from `runtime_transaction_context`. If it keeps such arguments, it refuses a mismatch.
  - Audit functions set actor, delegate and scope from context and accept only a closed set of event types. There is no generic "append this audit row".
  - The only exception is a delegated acting principal, which is accepted solely through a current delegation whose executor is the bound principal.

### SD-03 (high): no table-by-role privilege matrix

- **Evidence:** DB:9 names four tables `brain_worker` may not write and otherwise says "explicit SELECT/INSERT/column UPDATE". The policy template covers `brain_app` and `brain_worker` for every table (DB:46, DB:133). It never mentions `brain_operator`, which ADR-0086 decision 6 describes as function-based but whose shipped store writes tables directly (`operator_commands.py:121-143`, `:177-189`, `:243-254`, `:447-452`).
- **Attacks:** row security limits *where* a role writes, not *what*. Without a matrix:
  - A compromised worker inserts `review_decision`, `source_attestation` or `resource_access` rows in its KB and prepares evidence the API later accepts.
  - A compromised API session inserts `source_authority_selection` and activates a policy with no capability, because the capability check exists only in Python (`commands.py:126-135`).
  - Either inserts a `membership` row and raises a principal's role inside the KB.
- **Hidden trap:** `SELECT ... FOR SHARE` needs `UPDATE` privilege on at least one column. `hydrate` locks `resource_access` this way (`authx.py:244-252`). A plain `UPDATE` grant added to make it work would let the API loosen classifications.
- **Required change:** add a matrix of every table against `brain_app`, `brain_worker`, `brain_operator`, both issuer variants, `brain_provisioner` and both guard owners, with exact privileges and UPDATE columns. At minimum:
  - No data role writes `membership`; authority-row locks go through guard functions.
  - `brain_app` and `brain_worker` have no write on policy release, selection, attestation, context, operator command or tombstone tables.
  - `brain_worker` has no write on review or referral tables, and `resource_access` only where a named shipped path needs it.
  - Operator and commit writes are tied in the database to the bound principal, and operator writes also to a locked capability for that action.

### SD-04 (high): temporary tables defeat isolation in a pooled backend

- **Evidence:** DB:9 revokes schema `CREATE` but not `TEMPORARY`, which PostgreSQL grants to PUBLIC on every database by default. PostgreSQL searches `pg_temp` first for tables unless it is listed explicitly. DB:55 fixes `search_path=pg_catalog,brain_guard`, and 0021:34 uses `pg_catalog, public`; neither lists `pg_temp`. The pool has no session cleanup beyond defaults (`session.py:14-15`), and the ORM uses unqualified table names.
- **Attack across tenants:** SQL injection in one request runs `CREATE TEMP TABLE fact_slot (...)` or a temporary `resource_access`. The table survives commit and returns to the pool with the connection. A later request for tenant B on that backend reads and writes the attacker's table, with no row security. B's data is captured, or its authorization metadata is forged. No ticket check notices.
- **Attack on integrity guards:** shipped triggers have no fixed path and use unqualified names: `brain_assertion_v2_integrity` (0011:146-163), `brain_fact_slot_identity_integrity` (0012:153-172) and `f0004_guard_content_artifact` (`0008_f0004_content_contract.sql:300-321`). A temporary table of the same name satisfies the guard, which defeats S0009 AC2.
- **Related carriers:** `WITH HOLD` cursors, a session `search_path` and session advisory locks also outlive the transaction.
- **Required change:**
  1. Revoke `TEMPORARY` on the database from PUBLIC and every runtime role; preflight and startup verify it.
  2. End every fixed path with `pg_temp`, and qualify every relation.
  3. Give the older trigger functions a fixed path in 0022.
  4. Reset session state on pool return (at least `CLOSE ALL`, `RESET ALL`, `DISCARD TEMP`, `pg_advisory_unlock_all()`), and drop the connection if the reset fails.

### SD-06 (medium): ticket issuance is undefined for denials, delegation and operators

- **Evidence:** issuance "resolves current grants" (DB:11). `AuthorizationExecution` rolls back and records a denial in a *new* transaction (`execution.py:355-375`), which needs a new ticket. An operator holds a capability, not necessarily a membership (`commands.py:126-135`). In a delegated request, grants belong to the acting principal (`execution.py:224-252`).
- **Failure:** a user probes another tenant's resource, or access is revoked mid-request. No ticket can be issued, so the denial cannot be recorded and the caller gets 503 instead of the non-disclosing 404. The audit of exactly the interesting attempts is lost, and 503 versus 404 becomes an existence signal. A denied operator command has the same problem.
- **Required change:** define issuance for each case: member, delegated executor, operator, and denied or unresolved. Provide one narrow denial-audit path that needs no KB scope, takes its principal from the issuer's verified call, and stores no cross-tenant detail. The response must be the same 404 for "missing" and "other tenant".

### SD-07 (medium): context rows can match again after a restore

- **Evidence:** context is keyed only by backend pid and full transaction ID (DB:13).
- **Failure:** transaction IDs are unique within one cluster's life, not across a logical restore into a new cluster. Restored `runtime_transaction_context` rows carry old IDs, the new counter starts low, and container pids are small and repeat. A new, unbound transaction can match an old row and receive that tenant's scope without a ticket.
- **Required change:** also store and compare the transaction start time (`transaction_timestamp()`). Exclude or empty ticket and context tables on restore, and purge both on a schedule.

### SD-08 (medium): row security silently hides rows from owner checks and guard functions

- **Evidence:** FORCE row security applies to the table owner (DB:39). Policies name only `brain_app` and `brain_worker` (DB:46). The design gives no `BYPASSRLS` status for `brain_owner`, `brain_migrator` or the backup login (DB:9, DB:185-187). The 0021 downgrade refuses only if `SELECT count(*)` finds rows (0021:805-816).
- **Failures:** with no applicable policy PostgreSQL returns zero rows, not an error.
  - The downgrade check reads zero and drops populated audit tables.
  - `brain_capability_is_extraction` (0021:557-566) sees no jobs and lets an extraction principal hold the commit ceiling.
  - `brain_tombstoned` (0021:672) reports "nothing deleted" and deleted content becomes readable.
- **Required change:** state the row-security status of the owner, migrator, backup and guard roles. Run migrations and preflight with `row_security = off`, so filtering becomes an error. Give guard owners explicit policies for exactly the tables they read, and have each function prove its visibility in tests.

### SD-09 (medium): an empty claim can make the worker loop spin

- **Evidence:** the worker sleeps only when dispatch returns no row (DB:30). A due job whose artifact is leased by another job is eligible for dispatch, but `claim` skips it (`queue.py:384-394`). Heartbeats extend that lease (`queue.py:462-473`).
- **Failure:** two jobs for one artifact in one KB make every other worker loop without pause for the whole conversion. Each turn writes a ticket, a context row and a cursor update. A tenant can trigger this on purpose.
- **Required change:** make eligibility match what `claim` can take, including the artifact lease, or back off after an empty claim. Do both if cheap.

## Findings: shipped code to fix before F0018 Security signoff

### SD-05 (high): a deletion capability narrowed to one target can delete anything in the KB

- **Evidence:** for `AUTHORIZED_DELETION`, `_target` returns the event's `deletion_record_id` (`commands.py:89-92`). That ID is chosen by the caller and is never compared with the tombstone targets (`lifecycle.py:88-98`). CD:251 promises narrowing "to one target ID".
- **Attack:** an operator holds `record_deletion` narrowed to document X. They send `deletion_record_id = X` with tombstones for any other documents, assertions or facts in the KB. The capability matches. Those targets become unreadable to everyone, and tombstones are append-only.
- **Required change:** require the capability to cover every tombstone `target_id`: an un-narrowed capability, or exactly one tombstone whose target equals the narrowed ID. Add the negative test; the current target test covers only `release-policy` (`test_f0018_operator.py:73-99`).

### SD-10 (medium): revoking a capability can leave a duplicate active

- **Evidence:** `brain_capability_grant` always inserts (0021:597-600). The index is not unique (0021:306-307). `brain_capability_lock` accepts any matching row (0021:657-664). CD:278 says revocation takes effect at the next check.
- **Failure:** a grant is run twice after a lost response. The operator revokes the ID they know; the second row still authorizes.
- **Required change:** refuse a grant while an unrevoked, unexpired row exists for the same principal, scope, action and target, under a lock. Alternatively, revoke by that tuple.

### SD-11 (medium): any job writer can disable the commit principal

- **Evidence:** a principal counts as "extraction" if any `document_job.payload` names it as `actor_id` (0021:560-561). Both the grant and every lock check this across all tenants (0021:593-596, 653-656). Job payloads are written by runtime roles (`queue.py:324-338`).
- **Failure:** a compromised worker in tenant A enqueues a job naming tenant B's commit principal. Every commit by that principal is refused from then on. The check also scans the job table on every commit.
- **Required change:** the database must require a new job's `actor_id` to equal the bound principal and make the payload immutable to runtime roles. Index the lookup.

## Lower-severity findings

| ID | Severity | Evidence | Issue | Required change |
|---|---|---|---|---|
| SD-12 | low | 0021:332, 0021:400, 0021:437 | `event_id` has a single-column foreign key. Foreign-key checks bypass row security, so a row in tenant A can point at tenant B's event | The policy or a composite key must prove the event belongs to the row's own commit and scope |
| SD-13 | low | 0021:576-578; `test_f0018_operator.py:302` grants to 2099 | Expiry is mandatory but unlimited, so a grant can be permanent | Enforce a maximum lifetime in the function; Security sets the value |
| SD-14 | low | 0021:601-604, 0021:314 | The event stores only the asserted name | Also store `session_user`, client address and database time |
| SD-15 | low | DB:11; `grants.py:49-58` | A bound transaction holds a share lock on the authority row, so a hung or hostile session delays revocation without limit | Set role timeouts and document how to terminate the session. A role can change its own timeouts, so they are not a control against a hostile one |
| SD-16 | low | AP:223 (R24) | Roles are cluster-wide. Tests could leave login roles with known passwords beside the authentik database | 0022 sets no password. Preflight checks memberships and role settings as well as flags. Restrict `CONNECT` per database |
| SD-17 | low | `operator_cli.py:55`, `operator_cli.py:72` | `trace_id` has no length or character limit and goes to audit; token-file mode is not checked | Bound the value; refuse token files readable by others |
| SD-18 | low | `commit_delivery.py:38-72`; DB:28 | Delivery rows are created by the consumer itself, so "undelivered deliveries" misses events that have no row yet | Dispatch eligibility must include events without a delivery row |
| SD-19 | low | DB:33 | `active_job_count` shows host-wide load to every tenant's process, and one tenant can still fill the shared queue | Accept the count for v0.1 and never return it to clients. Record a per-tenant admission limit as follow-up |

## Attacks tried against the ticket scheme

| Attempt | Result |
|---|---|
| Data role sets a setting naming another tenant | Stopped: policies read guard context only (DB:11) |
| Replay in a later transaction, another backend or another login | Stopped by transaction ID, pid and role, **if** the role is read from `session_user`; `current_user` is the owner inside a definer function |
| Reuse a ticket after its transaction aborts | Stopped: consumption rolls back, but the transaction ID is dead |
| Steal a token from logs or `pg_stat_activity` | Useless outside its own transaction |
| Bind a second ticket in one transaction, also after `ROLLBACK TO SAVEPOINT` | Not specified; see condition 6 |
| Data role mints a ticket or writes context | Stopped if grants match the design, but nothing states the full execute list (SD-02) |
| Hold a transaction open past ticket expiry | Works by design: expiry limits binding only. The facade rechecks authority, and SD-15 covers the lock |
| Poison the pooled backend for the next tenant | **Succeeds** (SD-04) |
| Name another principal with the issuer credential | **Succeeds** (SD-01) |
| Match a stale context row after a restore | **Possible** (SD-07) |

## Answers to the three questions

1. **May one credential holder both provision a capability and use it in v0.1?** Yes, as a recorded residual risk for v0.1 only. The design has no verified operator identity with which to enforce separation, and the grant leaves an append-only event. Conditions: the provisioner credential stays off API, worker and operator CLI hosts' runtime configuration; SD-10, SD-13 and SD-14 are fixed; and Security compares the capability list with its approvals at each release. Two-person control is required before production (F0026).
2. **Is an asserted provisioning operator enough?** Yes for v0.1, as with delegation provisioning. The record must be labelled as asserted and must also carry what the database knows itself (SD-14). It is not proof of who acted. Named logins are required before production.
3. **May the issuer credential live in the document worker process?** Not as designed. The question understates the exposure: the shared issuer role can name any principal, not only the worker's. It becomes acceptable once SD-01 is fixed. The remaining risk is then that a compromised worker can request tickets for the KBs where its own principal is a member, with `brain_worker` privileges only. Limit that by giving the worker principal only the memberships it needs, and by the SD-03 matrix.

## Implementation conditions for 0022

Conditions 1 and 2 must be met in the design before coding. The rest bind the 0022 code and its tests.

1. The design is amended for SD-01, SD-02, SD-03, SD-04, SD-06, SD-07, SD-08 and SD-09, and Security re-reviews the changes.
2. The function contract table and the table-by-role matrix are complete, and a test compares both with `pg_catalog` exactly. Any extra grant, function or role membership fails.
3. Every `SECURITY DEFINER` function has a NOLOGIN guard owner, a fixed path ending in `pg_temp`, qualified names and no dynamic SQL. The test enumerates all such functions in the database, including extension schemas.
4. PUBLIC has no `EXECUTE` on any application function, now or later. Revoke it in the same transaction that creates the function. Set `ALTER DEFAULT PRIVILEGES` globally for each creating role, because a per-schema revoke does not remove the built-in PUBLIC grant.
5. `bind_scope` reads the caller from `session_user`, checks backend and full transaction ID, consumes the ticket atomically, and rechecks principal status, revision, and membership validity and expiry.
6. A transaction can bind once. A second bind is refused, including after a savepoint rollback, and only one ticket can be issued per backend and transaction.
7. Context and scope functions are `STABLE` and not parallel safe, are never `IMMUTABLE`, and raise one sanitized error when scope is missing.
8. Issuer logins are separate. Tests prove that the worker issuer cannot name another principal, target `brain_app`, self-provision an identity or call a browser-session function.
9. Data roles calling any function with another principal, tenant or KB are refused with no disclosure, no lock and no audit row under a false actor.
10. Runtime roles cannot create temporary tables. A pooled backend poisoned with a temporary table, held cursor, changed `search_path` or advisory lock is clean or discarded at the next checkout.
11. The trigger functions from 0007 to 0014 have fixed paths, and shadowing tests fail to bypass them.
12. Owner, migrator and guard visibility under FORCE row security is tested. Preflight and downgrade error out instead of counting zero. The extraction and tombstone checks are proved under the real roles after 0022.
13. Denied, revoked-mid-request, delegated and operator requests each leave exactly one correct audit record. A missing resource and another tenant's resource give the same 404.
14. Dispatch returns only tenant and KB. Tests cover two tenants progressing, an artifact-lease conflict without spinning, revoked and expired membership, concurrent first dispatch, and events with no delivery row.
15. Job `actor_id` equals the bound principal in the database, and runtime roles cannot change a job payload.
16. Cross-tenant references through single-column foreign keys are refused for delivery, receipt and command rows.
17. Ticket and context tables have bounded cleanup, are excluded or emptied on restore, and refuse a context row whose transaction start time differs.
18. Tokens and passwords never appear in logs, errors, migrations or evidence. 0022 creates login roles without passwords.
19. Preflight refuses an existing role with wrong flags, unexpected memberships or role-level settings. Startup refuses swapped, owner, superuser or `BYPASSRLS` credentials on each pool.
20. All isolation proofs run on real logins for each role. `SET ROLE` from an administrator session does not count.
21. SD-05, SD-10, SD-11, SD-12, SD-13, SD-14 and SD-17 are fixed with negative tests before F0018 Security signoff.
