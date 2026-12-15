# Test Plan — F0013 run 2026-12-13-bc44f6c0 (drift-reconcile)

- Reviewer: Claude / Quality Engineer
- Date: 2026-12-13
- Base `85d19c2`; final head `1de6d09` (see Head History in `test-execution-report.md`)

## Story-to-AC Mapping

All 46 ACs of S0001–S0007 are re-proved on the committed head. The authoritative map is `artifacts/test-results/ac-proof-map.json`. Each entry lists its proof nodes, and each node was checked against this run's JUnit output (the case count and result are recorded next to it). Entries that changed since run `2026-12-11-b713d54f`:

| AC | Change | Finding |
|---|---|---|
| S0001 AC1 | Added `test_s0001_ac1_inexact_foundation_dependency_is_unresolved` (`latest`, range and missing-digest variants on the real insurance-core module) | FR-QE-02 |
| S0001 AC3 | Added `test_foundation_reuse_guard_covers_any_composed_module` (third module, label and definition) | FR-ARCH-01 |
| S0001 AC4 | Prose proof replaced by node IDs `test_s0001_roles_never_become_party_types` and `test_s0001_replacing_role_parent_is_refused_without_gl_history` | FR-QE-06 |
| S0002 AC3–AC6, S0007 AC1 | The single aggregated `check_rdf` assertion is split into one parametrized node per declared query, named by AC, plus an integrity node | FR-QE-06 |
| S0004 AC3 | The refusal test spies on `FactAnswerPolicy.canonical_value` and asserts that the denied commit never reaches answer-boundary slot resolution. `test_any_basis_qualified_money_is_guarded_whatever_its_namespace` covers the generalised guard | FR-QE-05, FR-ARCH-01 |
| S0004 AC5 | Asserts each stored version → its commit → its allowed `authorization_decision` audit row | FR-QE-05 |
| S0006 AC2 | Added `test_s0006_ac2_foundation_byte_change_without_new_version_is_unresolved`: one foundation byte changed at version 1 gives `DEPENDENCY_UNRESOLVED`, and the committed foundation release bytes are unchanged | FR-QE-02 |
| S0006 AC6 | Asserts that the review row and the activation selection row each carry an allowed authorization decision plus exactly one operation record (`ontology_release_review`/`recorded` and `ontology_release_activate`/`selected`, both `succeeded`) | FR-QE-05, CR-R2 |
| S0002 AC3–AC6, S0007 AC1 (falsifiability) | `test_per_query_check_reports_mismatch_and_forbidden_rows` shows a per-query node fails on a wrong row and on a forbidden row | CR-R3 |

## Test Strategy

- **Unit (engine packages):** compiler and authoring refusals, qualifier and answer policy, and the generalised guards (RM-02). Each RM-02 test was run first against the unmodified source and failed (`artifacts/build-rm02-red-before.txt`: 8 failed), then passed with the change.
- **PostgreSQL integration:** the F0013 suite in disposable migrated databases (`BRAIN_MIGRATION_ADMIN_URL`), with `BRAIN_REQUIRE_POSTGRES=1` so that it cannot pass by skipping.
- **Semantic, RDF and examples:** the hash-locked `semantic-validation` image. Generated example fixtures must stay byte-identical.
- **Contracts:** `generate.py --check`, `compile --check` for both releases, AJV, the cross-consumer join, the install smoke test and the offline installed-distribution probe (now also loads the ISO 4217 minor units), and the Neuron shared bundle.
- **Full regression:** the complete engine suite on the cold image of the committed head (FR-QE-03). The result is kept in the repository.
- **CI guard proof:** with PostgreSQL unreachable, a test skips when the flag is unset and fails when `BRAIN_REQUIRE_POSTGRES=1` is set.

## Developer-vs-QE Test Ownership

Backend wrote the unit tests and the guard red-before proof. QE owns the AC map, the PostgreSQL and dynamic proofs, the full suite and coverage. DevOps owns the image and CI proofs.

## Test Data / Fixtures

These are synthetic development fixtures only, outside the frozen holdout. The third-module fixture (`commercial-property`, namespace `prop`) exists only inside a test's temporary directory. The shared `brain-factslots` `conftest.py` fixture change from run `2026-12-11-b713d54f` (`MemoryStore.slot` injects qualifiers with `dataclasses.replace`) is disclosed here, as FR-QE-07 required. Every brain-factslots unit test uses it, and all of them pass.

## Happy / Edge / Error / Auth / Regression Cases

Happy-path, edge, error, authorization and regression cases are as in the prior run's plan, plus the eight changes above. Authorization: a denied commit returns a non-disclosing 404, writes no version and makes no answer-boundary resolution. Denied or foreign installs write no rows and are audited.

## Risks And Mitigations

- The three restore tests need the Docker CLI, which the validation image lacks. They are classified as runtime-blocked and re-run unchanged on the host with the locked engine environment (they pass).
- The changed-line calculation cannot measure the offline installed probe in-process. It is listed with its execution evidence and never counted as covered.

## Result

PASS. Every AC has executed proof on the committed head.

## Observed Test Bindings

`artifacts/test-results/ac-proof-map.json`, `artifacts/test-results/*.xml`, `artifacts/contracts/*.xml|json`, `artifacts/security/dynamic-gl.xml`.
