# Test Plan — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Reviewer: Claude / Quality Engineer
- Date: 2026-12-29
- Result: PASS

## Strategy

Pure rules are tested offline. Everything that depends on the database runs on PostgreSQL 18.6 in owned databases at migration 0022. Each shipped process connects with its own two logins: the API as `brain_app`, the worker and the outbox process as `brain_worker`, the operator command line as `brain_operator`, the release command line as `brain_ontology`. Setup, inspection and some helper-level tests use an administrator. No executed test uses a holdout, a real document or a live model.

## AC to proof map

`I` = `engine/tests/integration/`, `S` = `engine/tests/security/`, `N` = `neuron/tests/integration/`. Test names carry the story and criterion.

| Story | ACs | Proof |
|---|---|---|
| S0001 | AC1–AC7 | `I/test_f0018_commits.py` and `I/test_f0018_operator.py` :: `test_s0001_*` (policy applicability matrix, requested against issued value, contradicting sources, decision record, attestation states, audit content); `engine/packages/brain-commits/tests/test_policy.py` |
| S0002 | AC1–AC7 | `I/test_f0018_commits.py` :: `test_s0002_*` (each missing control alone, ending source, later restriction, every basis field, revocation race, extraction principals); `I/test_f0018_source_statements.py` (stored version 2 assertions); `test_an_acceptance_proof_works_once_and_only_for_its_slot`, `test_read_basis_is_what_submit_then_accepts` |
| S0003 | AC1–AC3, AC5–AC7 | `I/test_f0018_commits.py` :: `test_s0003_*`, `test_referral_closes_on_reject_never_before_a_decision`, `test_a_referral_follows_the_task_that_replaces_its_own` |
| S0003 | AC4 | `I/test_f0010_retraction.py` and the F0008 temporal suites (`I/test_temporal_*.py`), which now commit through the coordinator |
| S0004 | AC1–AC7 | `I/test_f0018_commits.py` :: `test_s0004_*`, `test_read_attempt_shows_the_callers_own_outcome_only` |
| S0005 | AC1–AC4, AC7 | `I/test_f0018_commits.py` :: `test_s0005_*` (failure at every write, replay, lost authority, two races) |
| S0005 | AC5, AC6 | `I/test_temporal_*.py`, `I/test_temporal_immutability.py` (STATE, EVENT, ETERNAL, member slots); `S/test_f0018_runtime_roles.py` :: `test_no_role_reaches_a_control_table_or_a_forbidden_verb`, `test_the_app_writes_facts_only_with_the_commit_capability` |
| S0006 | AC1–AC7 | `I/test_f0018_delivery.py` :: `test_s0006_*` and lease, fence and parallel-worker cases; `I/test_f0018_process_configuration.py` :: `test_the_outbox_process_delivers_and_survives_a_failed_pass` |
| S0007 | AC1–AC7 | `I/test_f0018_dependencies_lifecycle.py` :: `test_s0007_*` (with a synthetic registered rule; as shipped every submitted derivation is refused) |
| S0008 | AC1–AC7 | `I/test_f0018_dependencies_lifecycle.py` :: `test_s0008_*`; `I/test_f0018_operator.py` |
| S0009 | AC1, AC5, AC6 | `S/test_f0018_runtime_roles.py`, `I/test_f0018_process_configuration.py` (real start-up of all processes), `N/test_f0018_worker_scope.py` |
| S0009 | AC2–AC4 | `S/test_f0018_runtime_roles.py` (every table, policy, privilege and function of `database-boundaries.md` compared with `pg_catalog`; attacks by real logins over two tenants and two knowledge bases) |
| S0009 | AC7 | `I/test_f0018_migration.py`; restore drill |
| S0010 | AC1 | F0011 pipeline: generate check, 663 shared cases in Python, generated models and AJV, wheel and source installation |
| S0010 | AC2 | `test_s0001_ac2_s0010_ac2_issued_answer_wins_over_a_requested_one` |
| S0010 | AC3, AC4 | The whole existing HTTP suite as `brain_app`; the S0005–S0009 cases above |
| S0010 | AC5 | `I/test_f0018_migration.py` :: `test_s0010_ac5_*` |
| S0010 | AC6 | `coverage-report.md`; `engine/benchmarks/f0018_commit_measurements.py` |
| S0010 | AC7 | Fresh plan review `2026-12-28-0a3132af`; synthetic fixtures only |

## Regression scope

Full engine and neuron suites, contract conformance and installation, the shell's type check, lint, unit tests and build, the browser suite in Chromium and Firefox, the restore drill, and dynamic probes of the running API.

## Out of scope

Screens, F0034 graph delivery, F0065 assessment, physical deletion and restore qualification (F0026), and the opt-in live-model proofs.
