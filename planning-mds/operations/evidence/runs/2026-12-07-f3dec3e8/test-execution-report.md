# F0010 remediation test execution

Role: Quality Engineer. Reviewer: Codex, with independent code/architecture review lanes. Date: 2026-12-07.
Result: PASS

## Commands Executed

Exact invocations and runtime environment are in commands.log; full stdout and machine results are retained under artifacts/. Container engine command: `/tmp/f0021-engine-venv/bin/python -m pytest -q --cov=brain_domain --cov=brain_temporal --cov=brain_persistence --cov=brain_provenance --cov=brain_contracts` with JSON coverage and JUnit outputs. BRAIN_MIGRATION_ADMIN_URL targets postgres for owned databases; BRAIN_DATABASE_URL targets isolated f0010_remediation_f3dec3e8 at migration 0019. No test cleanup was pointed at the populated brain database.

## Pass/Fail Counts

The broad container run produced 2327 pass, 3 runtime-environment failures, 5 skip. All three failures were existing operator-host Docker backup/restore drills; exactly those three unchanged tests passed in their documented host environment. Final reconciled disposition: **2330 passed, 0 unresolved failed, 5 skipped**. This is a reconciled result across the broad run and a targeted retry, not a claim that the initial run exited zero.

All 41 collected F0010 cases passed with zero skips: history 9, ETERNAL 3, migration 3, retraction/correction 25, historical review linkage 1. The first-CI obligation is historically completed by PR #78; this candidate adds all F0010 files through the PostgreSQL CI glob, but no new remote CI run is claimed before publication.

Cross-language conformance: 576 cases, 1728 actual Python/generated-model/AJV results, zero mismatches; 38 source conditionals and 132 conditional witnesses executed. Generator check passes for 131 artifacts. Ruff check/format pass (295 files); mypy passes (150 source files). Earlier temporal unit run passed 178 cases; lifecycle/domain run passed 125; those overlapping cases are not added to the reconciled 2330 count.

## Skipped Tests And Rationale

Five unchanged brain-jobs PostgreSQL tests require BRAIN_TEST_POSTGRES_URL, which is not configured for this F0010 invocation: competing_profiles_claim_one_artifact, expired_lease_fences_old_worker, recovers_a_worker_process_exit, fence_uses_time_after_waiting_for_a_lock, concurrent_submissions_never_exceed_the_depth_bound. Their fixture marks them skipped. No F0010 test is skipped; CI has a separate jobs PostgreSQL step. Full names/reasons are in JUnit.

## Raw Test Artifact Paths

- artifacts/final-engine-suite-ready-runtime.txt and artifacts/test-results/final-engine.xml: complete broad result.
- artifacts/host-restore-drills.txt and artifacts/test-results/host-restore.xml: exact three successful retries.
- artifacts/test-results/final-disposition.json: matching original failures to successful retry names.
- artifacts/coverage/final-engine.json: final consolidated executable coverage.
- artifacts/test-results/python-results.json; artifacts/test-results/ajv-results.json; artifacts/test-results/conformance.json: actual language outputs and joined proof.
- artifacts/contracts-check-final.txt, artifacts/final-ruff-check.txt, artifacts/final-ruff-format.txt, artifacts/final-mypy.txt.

## Failed / Retried Command History

1. Original `/opt/venvs/engine` runtime lacked later workspace provenance/ontology packages, causing 42 collection errors. No code edit was made for that failure; preflight verified source imports from the existing locked `/tmp/f0021-engine-venv`, then the unchanged broad command reran there.
2. Three backup/restore drills failed because the application validation image has no Docker CLI. Their source explicitly requires operator-host Docker access. The matching locked host interpreter and disposable owned databases ran those exact tests successfully. This is the documented execution-boundary exception for host Docker drills, not a skipped restoration layer.
3. Contract generation correctly refused editing immutable v1; the implementation instead publishes v2 and preserves released v1 byte-for-byte. A subsequent fixture-coverage label error was corrected to the shared F0011 case format before successful generation and conformance.
4. Initial lint/format nits were fixed before the final clean checks. All failures remain in commands.log and the corresponding artifacts.

## AC Coverage Result

C1: history PG actor audit differs from current reader, legacy explicit metadata gap, denied-source no materialization, required actor compatibility/conditional fixtures. C2: TemporalKind × missing-state copying matrix, full-bound metadata negatives, PG stored metadata and reason assertions, existing ETERNAL/source closure/race/rollback/replay. CR-L2: after 32 supersessions, oldest evidence still links; unrelated slot/KB refuse. CR-L3: original lifecycle schema/substitution fixtures run in contracts above pure domain. S0001–S0006 original suites reran in the broad result; the test plan and original story AC map define their scope. No new role, route, UI, model or learning feature.

## Frontend

frontend_in_scope is true because generated schemas/manifest/OpenAPI/UI metadata under experience/src/generated/contracts/v1 changed. There is no UI/component/route/style change. Feature-level frontend proof is the actual AJV conformance output over the generated bundle: 576 cases pass, with a matching digest to Python and generated-model output. Browser/visual tests are not applicable to this generated-contract-only surface.
