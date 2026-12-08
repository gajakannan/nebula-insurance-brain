# F0010 independent completion review

## Decision

**NOT DONE** under the framework feature-review completion rule. The feature is archived and its canonical closeout validates, but direct source inspection and focused probes contradict two delivery requirements. This is an audit finding, not an archive/status change. No implementation, tests, planning artifacts, generated graph or original evidence was repaired.

Reviewed 2026-12-07 against current checkout `270c521d81f8da689719520ec4af2e2db7bd5261`, feature diff `2976b50..270c521`, approved run `2026-11-30-119eb5ab`. Current branch is `feature/F0010-change-and-retraction-semantics`; remote PR #78 has merged. Roles applied from sibling nebula-agents: Product Manager, Architect, Quality Engineer, Code Reviewer, Security and DevOps. Three parallel review lanes assisted the PM.

## Findings By Severity

### C1 — History omits required actor kind

Owner: Backend; verification: QE. `F0010-S0005-read-change-history-under-current-authority.md:22` requires actor kind on each change row, despite marking AC1 complete. `engine/packages/brain-persistence/src/brain_persistence/change_history.py:148` constructs every output row without `actor_kind`. `brain_provenance/change_history.py` passes those rows through without enrichment. `planning-mds/schemas/change-history-result-v1.schema.json:113` defines this field as optional, so schema validation misses the unmet requirement. Existing integration assertions do not require it.

The focused `artifacts/actor-kind-repro.py` calls the real materialize method with a synthetic repository row: actor kind is absent and installed contract validation passes. This proves the output omission; it does not exercise PostgreSQL or authorization. Critical follows the role's explicit rule that an unmet AC blocks completion. Resolve the actor from authoritative commit/audit metadata, define legacy behavior explicitly, align schema requirements and assert actor kind in authorized PostgreSQL history results. Re-sign S0005 and revalidate closeout.

### C2 — Reviewed correction to a missing answer changes temporal metadata

Owner: Backend + Architect; verification: QE. ADR-0083 D3, lines 67–70, applies Rule R to `corrected` transitions from PRESENT to NOT_STATED/NOT_FOUND. It requires equal full bounds (instant, granularity, zone), and server copying of bounds, start basis and attestation. The approved assembly plan selects this design even though formal ADR acceptance is deferred.

`engine/packages/brain-temporal/src/brain_temporal/commit.py:587` sends only RETRACTED to the copy path. CORRECTED uses ordinary placement and constructs a successor from caller-derived placement/attestation at line 685. The policy's `same_range` check at line 794 compares TimeRange instants only. The focused `artifacts/correction-bounds-repro.py` supplies a reviewed CORRECT/NOT_FOUND answer with unchanged instants but changed bound granularity, zone and start basis. The actual service accepts it and persists those changed fields in its in-memory repository. This verifies a service-level design violation; it is not a database integration or full authorization test.

Apply Rule R consistently to corrected missing answers and cover changed metadata, copied attestation and unchanged valid range in regression tests. This is a separate delivered-semantics issue from the operator's pending ADR acceptance.

### H1 — F0010 PostgreSQL suites never run in CI

Owner: DevOps + QE. `.github/workflows/ci-gates.yml:129` runs full pytest without BRAIN_MIGRATION_ADMIN_URL. `engine/tests/fixtures/assertions/harness.py:64` skips owned-database tests when it is absent; F0010 inherits that fixture through factslots and temporal harnesses. The PostgreSQL jobs at workflow lines 249–308 enumerate prior-feature integration files and omit all three F0010 files: test_f0010_retraction.py, test_f0010_change_history.py and test_f0010_migration.py.

Thus green CI does not protect the feature's new PostgreSQL history, retraction, race/rollback and migration proofs. Add those suites to the owned PostgreSQL job, retain its migration-admin environment and publish selected test results. Do not treat the successful CI badge as proof those suites executed.

### H2 — Closeout test and coverage evidence needs a reproducible final revision

Owner: QE + PM. `2026-11-30-119eb5ab/test-execution-report.md:13` claims 1,019 tests; its cited `artifacts/test-results/f0010-suites.txt` has only the summary, without invocation or selection. Lines 14–15 cite commands.log for contract check.py and generate.py, but that log contains no pytest/check.py/generate.py invocation. This prevents independent verification of selection, runtime environment and exact executed revision from the cited evidence.

`coverage-report.md:11` explicitly says coverage predates the final decision-audit addition. Later commit 270c521 adds `engine/packages/brain-provenance/tests/test_change_history.py` to fix the per-package coverage gate; that file is absent from the approved run's changed_paths. Raw coverage JSON exists and supports the listed historical percentages, so this is evidence currency/reproducibility debt, not a claim that the reported tests never ran. Capture targeted final-revision commands, environment, complete results and changed-code coverage in a successor remediation package. Preserve original history.

### H3 — Archived planning entry points still describe an unfinished plan

Owner: PM. Archived README.md:48–53 still lists every story as Draft. GETTING-STARTED.md:3 says no runtime implementation exists and directs the reader to resume the old plan run. STATUS.md:26 says no runtime signoff has occurred, immediately before completed provenance. These conflict with Done story headers, 30 signoff rows and the closeout's documentation synchronization claim. The Code Reviewer role treats stale tracker state as at least High.

Reconcile the feature's entry points and setup instructions with delivered behavior. Structural tracker validators passing does not resolve these prose contradictions.

### Open accepted follow-ups (not newly discovered completion blockers)

- **ADR-0083 acceptance remains open.** ADR-0083:5–13 requires explicit operator acceptance; pm-closeout.md:21 explicitly defers it. ADR-0078:262 consequently still names the prior D8 behavior as accepted. The audit does not grant that acceptance. Recheck the proofs after repairing C2 and present a concrete ADR decision separately.
- **CR-L1, CR-L2 and CR-L3 remain unimplemented.** pm-closeout.md:39–41 accepts them as low and deferred: unused source_access on _commit_retraction (commit.py:812), full slot-version scan in resolve_review_decision (repositories.py:734), and validate_event's reverse contract dependency (brain_domain/lifecycle.py:82). Their original accepted disposition stands. Record durable receiving-work links, especially for CR-L2, whose closeout has no concrete target.
- **F0018 carry-ins remain future work.** Its README names the dependency but has no F0010-specific section for the three recommendations or the fresh plan-review and pre-edit KG checks at pm-closeout.md:22–23. F0018 is still Planned with zero stories, so these are pending planning obligations, not missed completed F0018 execution.
- **Shared development database is still at 0015.** Read-only SQL confirms the pm-closeout.md:24 local environment follow-up remains open. CI uses a separately migrated disposable database and its security step passes. This does not establish an F0010 security regression.
- **KG/contract notes are stale.** ADR-0083 graph metadata still says runtime proofs pending, while closeout says proofs met; contract-inventory.yaml still speaks in planning terms. Reconcile authored status notes during remediation without automatically accepting the ADR.

## Completion Checks

| Role | Disposition |
|---|---|
| PM | Archive/index/registry/roadmap identify the same approved run. Signoff rows exist. Feature prose remains inconsistent; deferments need receiving-work visibility. |
| Architect | Broad assembly/contract/KG binding exists; Rule R implementation fails C2. ADR acceptance explicitly pending. |
| QE | Historical PostgreSQL suite summaries and raw coverage exist, but final-revision proof and CI selection have H1/H2 gaps. |
| Code Reviewer | C1 fails S0005 AC1; three accepted low recommendations remain. No repair performed. |
| Security | Existing authorization and security report examined with raw dependency, secrets, SAST and DAST outputs; no additional security blocker established in this audit. This is not a fresh full security scan. |
| DevOps | PR CI follow-up completed; local database and new PostgreSQL suite coverage remain unresolved. |

Story dispositions: S0001/S0002/S0004 show no newly established delivery failure in this bounded review; S0003 correction representation and the selected design need C2 repair; S0005 fails AC1 through C1; S0006 compatibility/proof closeout needs H1/H2 and C2 reconciliation. Previous passing signoffs were not silently overwritten. No claim is made that all remaining ACs were independently re-executed.

Explicit downstream boundaries remain valid: F0018 owns review-to-commit orchestration and lifecycle event recording; F0020 owns history HTTP exposure; F0022/F0023 own UI; F0026 owns deletion/restore proof; F0056 owns derived invalidation; F0027 owns merges. Their absence does not make those items missing F0010 scope.

## Validation Evidence

FR2 completed all five current-framework checks with exit 0: feature closeout evidence, trackers, KG symbols, KG drift and framework templates. See lifecycle-gates.log, commands.log and artifacts/fr2.txt. These validate structure; direct evidence still controls completion judgment. Product's older lookup CLI rejects `--view routing`; scoped `lookup.py F0010 --fields summaries` succeeds. No graph regeneration was run by the audit.

Remote follow-up verified by QE/DevOps: PR https://github.com/gajakannan/nebula-insurance-brain/pull/78 merged; final 270c521 CI succeeds at https://github.com/gajakannan/nebula-insurance-brain/actions/runs/46563440407 and KG reproducibility succeeds at https://github.com/gajakannan/nebula-insurance-brain/actions/runs/46563440419. These post-closeout fixes complete the first-CI obligation, subject to H1's suite omission.

Focused source probes and their stdout are under artifacts/. They use existing service/repository code and test fixture ports, without editing production or test files. No full engine, container integration or security scan suite was rerun by this review.

FR4 uses gate_policy.py review-family/feature with code critical=2, code high=3, security critical=0, security high=0: NOT DONE. Passing structural validators cannot override concrete failed requirements.

## Artifact Trace

Primary reviewed artifacts: archived F0010 six stories, PRD, STATUS, README, GETTING-STARTED, assembly plan, inventory and examples; feature latest-run.json and approved run evidence-manifest.json; pm-closeout, gate decisions, test/coverage/code/security/deployability reports and their cited raw outputs; ADR-0083 and ADR-0078; relevant temporal, history, lifecycle, review-repository, schema and integration-test source; CI workflow; F0018 README. Original changed_paths and current diff are recorded in action-context.md and artifacts/diffs/current-head.txt.

Recommended sequence: repair C1/C2 with targeted behavioral tests; include F0010 PostgreSQL suites in CI; publish final-revision proof and coverage in a remediation run; reconcile feature prose and follow-up ownership; then seek the separately required ADR acceptance and perform fresh signoff/closeout. No release, merge, approval or lifecycle status was changed by this review.
