# Security completion review — F0014

Reviewer: Codex Security lane (independent of feature author Claude); 2026-12-19.
Product: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
PR90 head b8cf066; feature run 2026-12-18-bfac554b; candidate-audit.

## Decision

One High finding, zero Critical. Required S0007 authority is incomplete during a concurrent package-member addition. Route to Backend Developer with Security Reviewer for targeted rework; approval of the earlier feature action does not cover this newly observed issue.

## Findings By Severity

### High — SEC-FR14-01: authorize the member set that produced the returned result

Location: `engine/apps/api/src/brain_api/routes/packages.py:44` (key capture), `:49`, `:53`, `:56`, `:59` (body loaded after authorization using captured keys).

The route reads and retains the member keys before acquiring any authorization/resource lock. A writer may then append restricted member B and commit its new completeness result before `execution.read` begins, while reader R can read old member A but cannot read B. The route authorizes A, `others()` still returns only the original keys, and `package_view` returns the newly committed result containing B's artifact UUID in `processing`, and potentially form/component identifiers. R receives 200 instead of S0007 AC3's uniform 404. This is a real unprotected interleaving even if the authorization layer locks A during body loading: the writer can commit before that lock is acquired.

Raw corroboration:

- `engine/packages/brain-documents/src/brain_documents/reads.py:88` discovers current member keys; `:104`, `:116`, `:117` fetch and expose the latest result separately.
- `engine/packages/brain-documents/src/brain_documents/packages.py:322` inserts a new member and `:334` recomputes completeness in the writer transaction. `completeness.py` writes all member artifact IDs into processing.
- `engine/packages/brain-security/src/brain_security/execution.py:387` authorizes `prepare_reads`; `:400` rechecks that same captured set. It does not rediscover package members.
- `engine/packages/brain-persistence/src/brain_persistence/session.py:15` uses the normal engine configuration without repeatable-read snapshot protection; `engine/apps/api/src/brain_api/deps.py:133` opens the route session with no package lock.
- `planning-mds/features/archive/F0014-document-profile-model/F0014-S0007-read-profile-selection-and-package-completeness.md`, AC3 requires denial when any member is denied; the route's own lines 3–6 make the same promise.
- Review-local `artifacts/package-read-interleaving.py` executes the unchanged production route function's AST with deterministic collaborator scheduling. `artifacts/cs-package-read-interleaving.txt` exits 0: A alone is authorized, yet the response includes restricted B. This is a route-level reproduction with modeled collaborators, not a live PostgreSQL concurrency test.

Owner: Backend Developer; Security Reviewer verifies. Proposed mitigation: bind member discovery, required authority and the exact returned completeness result to one consistent package snapshot, or serialize discovery/loading against member changes with a safe lock order. Add a PostgreSQL race regression that commits a denied member between initial discovery and authorization and expects 404. Reviewer-requested target: 2026-12-21, before merge. Owner/operator acceptance and mitigation acceptance: PENDING; no approval is inferred.

The earlier `security-review-report.md` claim of complete authorization is contradicted by current raw code and the reproduction. Record this evidence drift explicitly.

## Completion Checks

Input parsing and offline profile constraints are explicit in `classification.validate_declared`, `parse_scoped`, `profiles.validate_profile`, `check_against_release`. Mutation callers use ingest decisions and audit records; `authority.require_all` refuses empty/short/denied responses. Content-only jobs omit model binding and invoke ingest only (`document_worker.py:_content_only`); selected jobs verify persisted lease identity before work. SQL migration interpolation uses fixed table/reason constants, with append-only triggers and tenant/KB composite FKs. Read responses set private/no-store and nosniff. No new secret or dangerous configuration was observed. No source repair was made.

Manifest-cited raw scans were inspected using review-local `security-raw-summary.py`: engine 91 and neuron 194 dependencies have zero advisories in their final artifacts; frontend has two moderate advisories retained as existing maintenance. Semgrep has three constant-SQL/benchmark findings; gitleaks SARIF has zero results. Bandit parses all files (zero errors), has 461 results including assertion-heavy tests; eight Medium, two in migration constant interpolation, others in tests. The report's short scan summary is not used as proof of no race. `artifacts/security/dast-routes-dynamic.txt` in the feature run shows seven successful probes, none tests package membership changing during a read.

Package IDs returned by the profile route were considered separately: S0007 explicitly mentions package references in the edge cases, so this lane does not raise a second finding merely for exposing an opaque package reference from an authorized document. The confirmed issue above reveals completeness payloads including restricted member identifiers.

## Validation Evidence and FR3 self-review

Commands and exact source extracts: `cs-package-line-evidence.txt`, `cs-reads-line-evidence.txt`, `cs-writer-line-evidence.txt`, `cs-execution-read.txt`, `cs-db-isolation.txt`, `cs-raw-scan-summary.txt`, `cs-dast.txt`. Findings cite raw paths, not summaries; the coordinator also inspected the reproduction. Skips: no new whole-repository scanner or live DAST run, because this lane audits the manifest-cited raw scans and verifies changed source directly; no live PostgreSQL race run, explicitly limited to deterministic route proof. No claim of full runtime exploit reproduction. Review outputs only; existing feature package remains untouched.
