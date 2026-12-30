# Feature Security Review Report — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Reviewer: Claude / Security Reviewer
- Date: 2026-12-29
- Result: PASS WITH RECOMMENDATIONS
- Re-reviews: two on 2026-12-29. The first (R47 to R53) ended in FAIL. The second (R54 to R57) is the current result

## Summary

- Assessment: PASS WITH RECOMMENDATIONS. No finding blocks approval.
- Open findings: Critical 0, High 0, Medium 0, Low 5, Informational 3.
- Resolved: SEC-F18-01, -02, -05, -11 (high) and -12.
- **Migration 0022 with the current hashes may be applied to a shared database**, under the conditions in "Statement on migration 0022".
- All 26 conditions of the design re-review are met. Condition 8 is met with a documented deviation.

No attack on the current code crossed a tenant or knowledge base boundary, obtained a scope without a grant, reused a ticket, raised a capability, or committed a value that its source contradicts.

## Second re-review: the changes R54 to R57

**SEC-F18-11 is resolved.** `DELIVERED_RULES` is an empty constant (`derivations.py:23`). `get_derivation_rules` in `deps.py` only returns it. It takes no request input, and I found no header, setting, environment variable or override in product code that can fill the set. Only tests override it.

I ran these requests with the shipped rule set and the commit capability granted. Nothing was written, except by the control.

| Request | Result |
|---|---|
| The original attack of SEC-F18-11 | 422 `derivation_closure_refused` |
| Other rule names: `*`, a trailing space, the synthetic rule of the tests | 422 `derivation_closure_refused` |
| Empty rule name, or an extra body field that names rules | 422 `validation_error` |
| Derivation without evidence | 422 `derivation_closure_refused` |
| No evidence and no derivation | 422 `ASSERTION_INELIGIBLE` |
| Contradicting value cited directly, or a missing answer for a source that states one | 202 `source_authority_conflict` |
| Correction or retraction without a decision, with an unrelated one, or with a correction of another source | 422 `review_decision_required` or `review_decision_invalid` |
| Control: the value that the source states | 201 |

My own request with the source cited only as ending evidence was refused for its dates, so it proves nothing. The repository test for that case (CR-F18-10) passed.

**Is marking enough against backdating?** Yes. An audit row that is more than five minutes off now always carries the database's own time.

- A caller cannot set, change or remove `database_time`. A false value was removed from a normal event and replaced in a backdated one.
- All 4 stored rows that were more than 330 seconds off, two of them with infinite times, were marked. So were a revoked membership and an authentication event.
- Marking is better than refusing here, because a slow or failed operation keeps its record. This also resolves SEC-F18-12: a failure event 301 seconds old is now stored.
- A shift of up to five minutes stays unmarked. I accept that.
- A reader who sorts by `occurred_at` alone can still be misled. See SEC-F18-13.

**Other changes**

| Change | Verdict | Evidence |
|---|---|---|
| Payload must be an object | Resolved | Array, text, number and JSON null are refused by `write_audit` |
| Dispatch test (SEC-F18-05) | Resolved | It passed in all 10 of my runs, three at a time in 9 of them. It now requires all six jobs, each claimed once |
| `rests_on_deleted` (R56) | Accepted | It asks an existing guard function about the caller's own slot, after the write and in the same transaction. A hit rolls back the whole commit. It gives no new access and discloses only a general code |
| Qualified assertions refused, missing answers stricter (R54) | Accepted | Both only narrow |

**Suites run again.** Runtime roles 33, other security suites 213, commits 58, delivery and lifecycle 36, migration, configuration and operator 39, `brain-commits` unit tests 43, worker scope 14. All passed.

**Condition for F0065.** The first registered rule reopens the path of SEC-F18-11. Its producer must bind the decision record to the exact result (R55), and that change needs its own Security review.

## First re-review: the changes R47 to R53

This section records the state before R54 to R57. The items that were open here are now resolved.

| Change | Verdict | Evidence |
|---|---|---|
| Foreign role members (SEC-F18-01) | Resolved | I granted each of the four roles to a test role, once with full rights and once with `ADMIN` only. Preflight and the startup check refused all eight cases and accepted a clean server |
| Audit scope and time in `write_audit` (SEC-F18-02) | Resolved for normal events; two gaps stay open | See below |
| Operator action test (condition 10) | Resolved | The test covers all eight operator actions, with a wrong and a right target. It passed |
| Parallel dispatch test (condition 20) | **Unreliable test** | It failed in 6 of my 9 runs. The dispatcher is correct, see SEC-F18-05 |
| Sentence for `bind_issuer_principal` (condition 8) | Resolved | `database-boundaries.md:101` |
| `require_support` (R47) | **Bypass found** | Direct commits are refused correctly. See SEC-F18-11 |
| `lock_basis_keys` (R49) | Accepted | Commits lock documents, assertions and slots in one fixed order, shared. A deletion takes the same order, exclusive. The keys are checked again after the lock. The test for a waiting deletion passed |
| No refusal after acceptance (R48) | Accepted | A resend that fails returns the original error and records nothing. It gives the caller no new information |
| Denied capability in a read (R51) | Accepted | `execution.py:430-438`; the audit row says denied, and the caller still gets 404 |
| R50, R52 | Accepted | R50 narrows. R52 changes nothing |

**Audit scope.** I sent 15 payload forms. A missing, null, partial, text or array scope is replaced or completed with the bound scope. A foreign or nested knowledge base is refused. A scalar payload is refused. One form gets past the rule: a payload that is itself a JSON array (SEC-F18-02).

**Audit time.** 295 seconds old is accepted. 301 seconds old or ahead, infinity and NULL are refused. Effects on normal paths:

- **Lock waits:** API lock waits end after 10 seconds, and successful decisions are checked again with a new time after the work. I found no normal success path that breaks.
- **Refused scope:** the time rule applies there too. No scope is added, because none is bound.
- **Bootstrap paths:** they use other functions, so they do not break, but they are not protected either (SEC-F18-02).
- **Slow failures:** a failure more than five minutes after its decision loses its audit row (SEC-F18-12).

**Suites run again on the new code.** Runtime roles 33, other security suites 213, commits 58, delivery and lifecycle 34, migration, configuration and operator 39: all passed. Worker scope: 13 passed, 1 failed.

## Scope and method

The review covers the uncommitted F0018 change on `e85b165`, 213 listed files. The first review covered all of it. The re-reviews covered the changes R47 to R57. The migration files now have these SHA-256 values. A later change to either needs a new Security look.

- `0022_f0018_runtime_isolation.py`: `94f6b46416b9910ab15c1695cb7d8e6cbc09978e5546109b073e78ae63d28ab6`
- `0022_f0018_guard_functions.sql`: `0630adbce866b5a4e3214ce8df90f2f84886b74a0e795acdbd7ab39c14803cd2`

I read both files completely, and the application and operations code named under "Reviewed surfaces". I then wrote my own attack scripts and ran them on disposable databases, connecting as the real logins. `SET ROLE` was not used as proof.

In the first review I also ran these existing suites myself, and all passed. The repeated runs are listed above.

| Suite | Passed |
|---|---|
| `test_f0018_runtime_roles.py` | 31 |
| Other suites in `engine/tests/security` | 211 |
| `test_f0018_commits.py` | 56 |
| `test_f0018_delivery.py`, `test_f0018_dependencies_lifecycle.py` | 29 |
| `test_f0018_migration.py`, `test_f0018_process_configuration.py`, `test_f0018_operator.py` | 39 |
| `neuron/tests/integration/test_f0018_worker_scope.py` | 13 |

## Reviewed surfaces

- Database: roles, grants, row security, guard functions, trigger paths, upgrade and downgrade.
- Scope and authority adapters: `runtime_scope.py`, `guarded.py`, `authx.py`, `execution.py`, `tenancy.py`.
- Commit and operator code: `commits.py`, `coordinator.py`, `operator_*.py`, `provision_capability.py`.
- Processes: API dependencies, startup and errors; worker identity, worker CLI, integrity sweep, outbox projector, ontology CLI.
- Operations: `enable_local_logins.py`, `backup.sh`, `restore.sh`, Compose, CI, runtime-roles runbook.

## Threat boundary

| Subject | Can reach | Cannot reach (tested) |
|---|---|---|
| Data login without a ticket | No tenant row | Every table with a row policy raises `brain_scope_missing`. A few child and event tables return zero rows. Control tables are refused |
| Data login with a ticket | One knowledge base, one transaction | Other knowledge bases or tenants, control tables, a second scope |
| Issuer login | Guard functions for its own data role | Tables, other data roles; for worker and ontology, any unbound principal |
| Operator with a capability | Records for the capability's action and target | Another action or target, facts, granting capabilities |
| Provisioner | Capability and issuer binding, with an audit row | Tables |

**Accepted residual:** whoever fully controls the API process holds both API logins and can act as any registered principal with `brain_app` rights (ADR-0086 D7). The operator issuer can also name any registered principal, but gets a scope only if that principal holds a current operator capability.

## Attacks with real logins

| Attack | Result |
|---|---|
| Read another knowledge base of the same tenant | No foreign row in any table with `knowledge_base_id` that `brain_app` can read |
| Read or write a foreign tenant's rows | 17 tenant tables seeded with foreign rows. None visible, and no insert or update accepted, for `brain_app`, `brain_worker` and `brain_operator` |
| Ask for a ticket for a foreign tenant, a foreign knowledge base or a mixed pair | A ticket is issued, but it carries only a denial. After binding, all tested reads raise `brain_scope_missing`. The control for `brain_app` and `brain_worker` in the own knowledge base works |
| Replay a ticket in the same or the next transaction; use it on another backend or as another role; use NULL or the digest as the token | Refused, `brain_ticket_invalid` |
| Get a second ticket in one transaction | Refused, unique key |
| Carry rows over with a prepared plan | Refused without a scope; in scope B it returned only B's rows |
| Delegation that is revoked, expired, not yet valid, for another knowledge base, or another executor's | No scope. The cause is in the audit row only |
| Temporary objects, new schema, `session_replication_role`, `SET ROLE`, `SET SESSION AUTHORIZATION`, file read, `COPY PROGRAM`, `CREATE EXTENSION`, `pg_authid` | Refused for all nine tested logins |
| Call internal guard functions, or issue a scope as a data role | Refused, no `EXECUTE` |
| Grant a capability to oneself, or bind an issuer | Refused, no `EXECUTE` |
| Lock a capability for another target, or switch to a second action | No capability returned; `brain_capability_bound` |
| Operator writes a record for another action or target | Refused by row security. For a deletion, the commit fails without a matching tombstone |
| Close or tighten a fact slot other than the capability's | Refused |
| Update an audit row, name a foreign scope, or use an event type outside the closed list | Refused |
| Backdate a decision or event, or leave out its scope | Kept, but marked with the database time; a missing scope is added |
| Commit a value that the cited source contradicts | Refused, also with a derivation block (R55) |
| Worker rewrites the manifest of an artifact that is past the legacy state | Refused by the 0008 trigger |
| Distinguish an unknown resource from a foreign one through a guard function | Same error |

## Auth / Authz: the 26 conditions for 0022

"PY" is `0022_f0018_runtime_isolation.py`, "SQL" is `0022_f0018_guard_functions.sql`, and "T" is `engine/tests/security/test_f0018_runtime_roles.py`. Line numbers are from the first review; later lines in these files moved by up to about 70.

| # | Condition | Status | Evidence |
|---|---|---|---|
| 1 | Catalog equals the design | Met | PY 78-302; T:123, 158, 206, 228, 261 |
| 2 | Definer functions are safe | Met | SQL function headers; T:276. My query found one definer function outside `brain_guard`, the attempt guard of R45, with a safe path |
| 3 | PUBLIC has no `EXECUTE` | Met | PY 668-671, 720-723; T:276, 300 |
| 4 | `bind_scope` checks caller, transaction and grant | Met | SQL 285-333; T:359, 496; own replay attacks |
| 5 | One bind per transaction | Met | SQL 25, 300-304; T:359, 393; own attack |
| 6 | Context functions stable, one error | Met | SQL 74-150; T:276, 359 |
| 7 | Four issuer pairs separated | Met | SQL 201-220; T:393, 405, 453; own attacks |
| 8 | Bind only an active service principal | Met with an accepted, documented deviation | `brain_ontology_issuer` may also be bound to a person, because a person activates ontology releases. Binding is offline, approved and audited. The design text now says so |
| 9 | No foreign principal, tenant or knowledge base | Met | SQL 781-797; T:764; own attacks |
| 10 | Capability target enforced | Met | SQL 140, 644-678; PY 398-437; `test_every_operator_action_inserts_for_its_own_target_only`; own attacks |
| 11 | Denial cause in the audit only | Met | SQL 19-20, 704-705; T:453; own test of `delegation_inactive`; same 404 for unknown packages |
| 12 | Worker inserts are positive lists | Met | PY 440-445; T:634 |
| 13 | References owner-bound | Met | PY 452-464; T:330, 812 |
| 14 | Job actor is the executor | Met | PY 438; T:634 |
| 15 | Sweep, backfill, repair as worker | Met | PY 90-102, 317-328; `test_f0018_worker_scope.py:319`. Backfill and repair checked by reading |
| 16 | No temporary tables, clean pool | Met | `runtime_scope.py:168-233`; T:894; own attacks. Startup checks which settings a role has, not their values; the application sends its own values |
| 17 | Trigger paths fixed | Met | PY 672-673; T:276 |
| 18 | Owner visibility proved | Met | PY 644, 736; T:833; `test_f0018_migration.py` |
| 19 | Preflight and startup refuse wrong roles | Met | PY 586-613; `runtime_scope.py:355-397`; T:848, 874; runbook step 2. Members of the guard roles are refused too since R53 |
| 20 | Dispatch | Met | SQL, `next_dispatch_scope`; `test_f0018_worker_scope.py`, with parallel first dispatch; T:956. In 12 own rounds, six parallel workers claimed all six waiting jobs exactly once |
| 21 | Ticket cleanup, restore | Met | SQL 270-274; `backup.sh`, `restore.sh`; T:506 |
| 22 | `WITH CHECK` only, lock grants | Met | PY 404-450; T:228, 605 |
| 23 | Closed reasons, register | Met | SQL 566-612, 823-849; `tenancy.py:384-389` compares first |
| 24 | No secrets | Met | T:936; roles are created without a password |
| 25 | Proof with real logins | Met | T connects as each login; so did I |
| 26 | Projector is the worker, no fallback | Met | `outbox_projector.py:102-122`; T:956; `test_f0018_process_configuration.py` |

I also installed 0001 to 0022 on a fresh database with the `age` and `vector` extensions, then dumped and restored it. Owners, grants, policies, functions and triggers were the same, except for the notation of one equivalent policy expression. `brain_app` has no right on `ag_catalog`.

## Changes after the design PASS

| Item | Widens access? | Reason |
|---|---|---|
| R38 | No, narrows | The slot is required, and only the caller's own attempt is returned |
| R39 | No, narrows | One knowledge base per request |
| R40 | No | A delegated worker job is denied. This is a functional limit, OPS-F18-01 |
| R41 | No | Restore uses a new container, restores roles first, and empties tickets |
| R42 | No, narrows | The API container no longer has the migration login |
| R43 | No | A package resolves only its owner. Membership is still checked (SQL 248-268), and every member still needs a `read` decision |
| R44 | No | The replacement review task inherits the original's restrictions (`repositories.py:557-565`) |
| R45 | Not in a usable way | The trigger now reads audit rows as `brain_bootstrap_guard`. It returns nothing but success or refusal, takes no caller argument, and has a fixed path |
| R46 | Minimal | `brain_ontology` may write one more audit event type. It gains no data access |

## Validation

Contract schemas and domain types validate requests before any write. Guard functions check their own arguments again. Values reach SQL as bound parameters; `guarded.call` puts only constant names into the statement. No validator was relaxed. An answer needs a cited source that states it, and no derivation is accepted in this release.

## Audit / Logging

Decisions, refusals, capability changes, issuer bindings and lifecycle records each leave an audit row. The database sets the actor, so it cannot be forged. A refused commit is decided again in a new transaction, so a caller who lost access gets the generic denial. Worker and projector errors log a fixed code or the error class only. Rows with a time that is far off carry `database_time` (SEC-F18-13 tells readers how to use it).

## Secrets / Config

No default database URL remains in a process. Missing, swapped, owner or administrator logins stop the start. Worker credentials come from a 0600 file. The administrator login of `docker-compose.yml` is covered by SEC-F18-08.

## Scan disposition

I checked the stored results and their triage. I did not run the scanners again.

| Class | Ran | Result and my judgement | Artifact |
|---|---|---|---|
| dependency | yes | Engine clean. Neuron: 4 packages. Frontend: 3 advisories. All predate F0018; the lock files gained only `brain-commits`. See SEC-F18-06 and -07 | `artifacts/security/dependency-python-engine.json`, `dependency-python-neuron.json`, `dependency-frontend.json` |
| secrets | yes | Clean | `artifacts/security/secrets-gitleaks-20261229-060923.sarif` |
| sast | yes | 8 results. I agree with the triage: constant names in SQL, benchmark lines, and deliberate forged tokens in the probe. Test files were skipped | `artifacts/security/sast-semgrep-20261229-060923.sarif` |
| dast | yes | 147 requests over 15 operations, 0 failures. Coverage limits are in SEC-F18-09 | `artifacts/security/dast-probe.txt` |

**Advisories.** `agents/security/SKILL.md` gives no exemption for old advisories, so I judged each by reachability.

| Package | Reachable? | Severity here |
|---|---|---|
| pypdf 6.21.4, CVE-2026-150312 | Yes. `docling_adapter.py:111-119, 131` reads submitted PDFs | Low. It runs only in the conversion child process (`conversion_process.py:408`). The committed settings give that process a kernel memory limit, no network and no credentials. The effect is one failed conversion |
| litellm 1.100.4, CVE-2026-89032 | No proxy use found | Low |
| pillow 13.0.0, CVE-2026-137940 | No `ImageMath` use found | Low |
| transformers 5.17.0, CVE-2026-145808 | No; only `AutoTokenizer` is used, not `serve` | Low |
| parse5 7.3.0 (rated high by the tool), semver | Development and test tools only | Low |

## OWASP Top 10 coverage

| Category | Status | Notes |
|---|---|---|
| A01 Broken Access Control | OK | 26 conditions and the attacks above |
| A02 Cryptographic Failures | OK | Random 256-bit tickets, stored as digests |
| A03 Injection | OK | Bound parameters; fixed function paths |
| A04 Insecure Design | OK | SEC-F18-11 is resolved. API issuer trust is a declared residual |
| A05 Security Misconfiguration | Issue, low | SEC-F18-08 |
| A06 Vulnerable / Outdated Components | Issue, low | SEC-F18-06, SEC-F18-07 |
| A07 Identification & Authentication | OK | Worker and operator credentials are verified; issuers are bound |
| A08 Software & Data Integrity | Issue, low | SEC-F18-03, SEC-F18-04 |
| A09 Security Logging & Monitoring | OK | SEC-F18-13 is informational |
| A10 Server-Side Request Forgery | OK | No new outbound address from user input found |

## Findings

Open: Critical none, High none, Medium none, Low five (SEC-F18-03, -04, -06, -07, -08), Informational three (SEC-F18-09, -10, -13). Resolved findings stay here for the record, and describe the code before the fix.

### SEC-F18-11 — High, RESOLVED by R54 and R55: a derivation block bypasses the source support check

- **Location:** `brain-persistence/.../commits.py`, `cited` (`stated -= behind`) and `decision_is_current` (line 1091); `brain-commits/.../coordinator.py:595-600`; `brain-commits/.../derivations.py:35-77`.
- **What:** R47 exempts evidence that also stands behind a derivation input. A caller may cite only such evidence, and then nothing is compared with the proposed value. `rule_ref` is free text that no release backs. The decision record may be any current ACCEPT or CORRECT in the knowledge base, except an ACCEPT on a commit referral. It need not concern this slot, input or value.
- **Scenario, run over HTTP:** the only cited source states USD 2,000,000.
  1. A direct commit of 5,000,000 is refused with 202 `source_authority_conflict`, as intended.
  2. The value 2,000,000 from the same source is accepted in another slot.
  3. The caller sends 5,000,000 again. The request names that slot as a derivation input, an invented rule, and an accepted review about a different document.
  4. The answer is 201. The fact reads 5,000,000, and its source basis says `AUTHORITATIVE`.
- **Who can do it:** a principal with the commit capability for the slot and read access to the sources. No tenant boundary is crossed, and the derivation record stays visible.
- **Why high:** the result and the attacker are the same as in CR-F18-01, which was rated high. The extra steps are easy. `commit-design.md` promises that "no inference bypass is created".
- **Fix, simplest:** refuse a derivation block from the public API until a real producer with released rules exists (F0065). The synthetic tests can use an internal entry point.
- **Fix, otherwise:** accept only released rules, bind the decision record to this slot, these inputs and this exact value, and never record a derived result as directly supported by the source. Add the scenario as a test in both cases.
- **Owner:** Backend Developer; Architect for the rule. 
- **Resolution:** the simplest fix was taken: no rule is registered, so every derivation is refused. Tested over HTTP, see the second re-review.

### SEC-F18-12 — Low, RESOLVED by R57: a slow failure loses its audit row

- **Location:** SQL 703-706 with `execution.py`, `_persist_fresh`; `content_publication.py`, `publish`; `content_operations.py`, `_batch`.
- **What:** a failure is written with the time of the original decision. After five minutes the database refuses it. I confirmed the refusal in SQL and read the callers.
- **Scenario:** the worker may wait up to 10 minutes on one statement. A publication that fails after that ends as `AuthorizationUnavailable`, without a row about the failure. Nothing is released or committed. A clock difference of more than five minutes between a process and the database stops all audited work in the same way.
- **Resolution:** the event is kept and carries both times. A clock difference no longer stops audited work.

### SEC-F18-01 — Low, RESOLVED by R53: foreign members of the guard roles are not detected

- **Location:** PY 586-606; `runtime_scope.py:355-365`.
- **What:** preflight and startup check which roles a Brain role belongs to. They do not check who is a member of `brain_owner`, `brain_scope_guard`, `brain_bootstrap_guard` or `brain_migrator`.
- **Scenario:** a database administrator once granted `brain_bootstrap_guard` to another login. 0022 installs without a warning, and that login can use the guard owner's rights. In a rolled-back transaction, preflight accepted such a member.
- **Resolution:** preflight and startup now refuse them, tested in eight cases.
- **Owner:** Backend Developer.

### SEC-F18-02 — Low, RESOLVED by R53 and R57: audit time and scope could be misleading

- **What it was:** a compromised process could backdate an audit row or leave out its scope.
- **Resolution:** the bound scope is always added, a foreign one is refused, a payload that is not an object is refused, and a time that is far off is marked by the database. This now also covers operational and authentication events.
- **Small remains:** see SEC-F18-13.

### SEC-F18-03 — Low, confirmed: an unused artifact ID can be reserved from another knowledge base

- **Location:** SQL 577-582.
- **What:** `register_resource_access` accepts any artifact ID that does not exist yet, so that a submitter can register before the import.
- **Scenario:** a compromised worker that learns or predicts a future artifact ID registers it first. The rightful registration then failed with a duplicate key. No data is disclosed.
- **Fix:** derive the ID from tenant and knowledge base inside the function, or keep reservations in a table keyed by owner.
- **Owner:** Architect.

### SEC-F18-04 — Low, confirmed: event content is not tied to the capability's action

- **Location:** PY 404-414.
- **What:** with any one operator capability locked, `brain_operator` can insert `canonical_commit` and `outbox_event` rows with free content. `brain_app` with one commit capability can add outbox events too.
- **Scenario:** a compromised operator process with a narrow capability emits a false semantic event in its own knowledge base. Facts and lifecycle records stay protected, and the knowledge base boundary holds.
- **Fix:** tie the event type to the locked action, and let consumers read the source record rather than trust the event.
- **Owner:** Architect.

### SEC-F18-05 — Low, RESOLVED: missing and unreliable tests

- **What it was:** two required tests and one design sentence were missing, and the first version of the dispatch test failed at random.
- **Resolution:** all three exist. The dispatch test now allows an empty answer and retries. It passed in all 10 of my runs.

### SEC-F18-06 — Low, reachable, pre-existing: pypdf CVE-2026-150312

- **Location:** `docling_adapter.py:111-119, 131`.
- **Scenario:** a crafted PDF uses much memory. The conversion process reaches its limit and that document fails. `isolation: watchdog` is weaker and must stay limited to trusted local files.
- **Fix:** raise pypdf to 7.2.0 or later. DevOps rates this medium in DEP-F18-01; its earlier date can stand.
- **Owner:** AI Engineer.

### SEC-F18-07 — Low, not reachable, pre-existing: other advisories

- **Location:** `neuron/uv.lock` (litellm, pillow, transformers) and the `experience/` lock file (parse5, semver).
- **Scenario:** none found in the current code. New use of the affected functions would change that.
- **Fix:** raise litellm to 1.101.0 and transformers to 5.25.0, and pillow when a fix exists. Raise parse5 and semver with the next frontend change.
- **Owner:** AI Engineer; Frontend Developer.

### SEC-F18-08 — Low, confirmed by reading, pre-existing: local administrator login

- **Location:** `docker-compose.yml:16-19`.
- **What:** the local database publishes port 5432 on all interfaces, with a well-known superuser password.
- **Scenario:** someone on the same network logs in as superuser, and row security does not apply to that login.
- **Fix:** bind the port to `127.0.0.1`, and never use this file for a shared database.
- **Owner:** DevOps.

### SEC-F18-09 — Informational: DAST coverage

The probe used one person without a grant, and the cookie routes were not mounted. The security suites cover those routes and members with grants. Add a member of another knowledge base to the probe.

### SEC-F18-10 — Informational: server functions open to every login

Each login can create large objects, take advisory locks and change its own role defaults. A compromised process could use this to fill the disk or block work. The application sets its own path and timeouts at each connection. Consider revoking `lo_create` and related functions from `PUBLIC`.

### SEC-F18-13 — Informational: how to read audit times

- **Readers:** a report, export or alert must use `payload.database_time` when it exists, not only `occurred_at`. A search found no code outside the migration and its test that uses the field yet.
- **Not marked:** `append_session_event` takes the caller's time without a mark. Only the API issuer login can call it.
- **Not checked:** in a transaction without a scope, a denied or failed event may name a foreign scope in its payload. Such a row has a `denial_cause` when access was refused, so it can be recognised.
- **Unusual values:** a time of infinity is stored and marked. A reader must be able to handle it.
- **Fix:** add the reader rule to the audit documentation, and mark session events too with the next migration.
- **Owner:** Architect.

## Verdict per story

| Story | Verdict | Note |
|---|---|---|
| S0001 Source authority policy | PASS WITH RECOMMENDATIONS | SEC-F18-04 |
| S0002 Authority at commit | PASS WITH RECOMMENDATIONS | SEC-F18-04 |
| S0003 Revalidate proposals | PASS | |
| S0004 Refusals and referrals | PASS | SEC-F18-13 is informational |
| S0005 Atomic commit | PASS | |
| S0006 Outbox delivery | PASS WITH RECOMMENDATIONS | SEC-F18-04 |
| S0007 Derivation dependencies | PASS | No derivation is accepted until F0065 registers a rule |
| S0008 Lifecycle and tombstones | PASS WITH RECOMMENDATIONS | SEC-F18-04 |
| S0009 Database isolation | PASS WITH RECOMMENDATIONS | SEC-F18-03, -08, -10, -13 |
| S0010 Compatible delivery | PASS WITH RECOMMENDATIONS | SEC-F18-06, -07, -09 |

## Statement on migration 0022

**Migration 0022, with the two hashes above, may be applied to a shared database**, if all of these hold. Clearances for older hashes are void.

1. The runbook order is followed: writers stopped, backup taken, one password per login from the secret store, issuers bound, `CONNECT` revoked from `PUBLIC` on the other databases of the server.
2. This query shows only `brain_migrator`, as a member of the first three roles. The migration and every process start now check this too. The query confirms it by hand:

   ```sql
   SELECT roleid::regrole, member::regrole FROM pg_auth_members
   WHERE roleid::regrole::text IN
     ('brain_owner', 'brain_scope_guard', 'brain_bootstrap_guard', 'brain_migrator');
   ```

3. The administrator password is not the Compose default, and the database port is not open to a wider network.
4. No process keeps the migration, administrator or provisioner login.
5. The clocks of all hosts and the database are synchronised. Otherwise audit rows are marked as far off for no real reason.

If a fix changes either file, this clearance ends. This statement is a Security clearance. It does not replace the user's decision to migrate.

## Not checked

- `require_support` in `brain-commits/src/brain_commits/policy.py` changed after my last test run (the fix for CR-F18-15). I have since read the change: it can only refuse more commits, never accept more, so the result and the clearance stand. I ran no test on it myself.
- The shared database and the running local containers were not touched. No upgrade on a copy of real data was run by me.
- Scanners, the browser suite, the restore drill script and the CI workflow were not run again. I tested dump and restore of 0022 separately, and read the scripts.
- The attacks assume an unmodified PostgreSQL. Timing differences between an unknown and a denied resource were not measured (known from F0014).
- Fetch of real identity provider tokens by the worker was not attacked; its tests use a synthetic provider.
- 9 tenant tables could not be seeded with foreign-tenant rows. They are covered by the read test between two knowledge bases, where `brain_app` can read them, and by the policy comparison.
- Not every one of the 213 files was read. Generated contracts, user interface types and planning text were left out.
- Load and denial-of-service behaviour, and backfill and repair as live runs.
- In the re-reviews: the dump and restore, and the fresh install with `age` and `vector`, were not repeated. No five-minute operation was run through the application; the late event was tested in SQL. Deadlocks between a commit and a deletion were judged from the lock order. The scanners were not run again on the changed files.

## Recommendations

Nothing has to be fixed before approval. The deferred items each need the PM Acceptance Line in `pm-closeout.md`.

- [low] SEC-F18-03 bind artifact ID reservations to their owner — owner: Architect; follow-up: F0026; non-blocking
- [low] SEC-F18-04 tie event types to the locked action — owner: Architect; follow-up: before a consumer acts on operator events; non-blocking
- [low] SEC-F18-06 raise pypdf to 7.2.0 or later — owner: AI Engineer; follow-up: DEP-F18-01; non-blocking
- [low] SEC-F18-07 raise the packages that are not reachable — owner: AI Engineer and Frontend Developer; follow-up: DEP-F18-01, DEP-F18-02; non-blocking
- [low] SEC-F18-08 bind the local database port to 127.0.0.1 — owner: DevOps; follow-up: next Compose change; non-blocking

## Result

PASS WITH RECOMMENDATIONS
