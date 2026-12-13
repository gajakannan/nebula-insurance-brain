# Test Plan — F0013 run 2026-12-11-b713d54f

Owner: Codex / Quality Engineer. State: execution complete; ordered G2 evidence validation follows the QE verdict.

## Story-to-AC Mapping

Each identifier below is a required proof case, to be reconciled to exact implemented pytest nodes and durable result artifacts in test-execution-report.md. Unit/module tests belong under brain-ontology and brain-factslots; PostgreSQL cross-service cases belong under engine/tests/integration/test_f0013_*.py; semantic examples and RDF use product validation commands.

| Story | AC | Lane | Test ID | Owner |
|---|---|---|---|---|
| F0013-S0001 | AC1 | Unit / module / examples / regression | module_dependency_refusals | Backend + QE |
| F0013-S0001 | AC2 | Unit / module / examples / regression | section_23_inventory_and_reference_closure | Backend + QE |
| F0013-S0001 | AC3 | Unit / module / examples / regression | foundation_term_reuse | Backend + QE |
| F0013-S0001 | AC4 | Unit / module / examples / regression | role_closure_and_authoring_refusal | Backend + QE |
| F0013-S0001 | AC5 | Unit / module / examples / regression | role_kind_reuse | Backend + QE |
| F0013-S0001 | AC6 | Unit / module / examples / regression | future_classes_are_declarations_only | Backend + QE |
| F0013-S0001 | AC7 | Unit / module / examples / regression | temporal_kind_and_deterministic_validation | Backend + QE |
| F0013-S0002 | AC1 | Unit / module / examples / regression | policy_term_cardinality | Backend + QE |
| F0013-S0002 | AC2 | Unit / module / examples / regression | policy_account_boundaries | Backend + QE |
| F0013-S0002 | AC3 | Unit / module / examples / regression | scoped_policy_numbers | Backend + QE |
| F0013-S0002 | AC4 | Unit / module / examples / regression | program_master_local_accounts | Backend + QE |
| F0013-S0002 | AC5 | Unit / module / examples / regression | product_composition | Backend + QE |
| F0013-S0002 | AC6 | Unit / module / examples / regression | requested_vs_issued | Backend + QE |
| F0013-S0002 | AC7 | Unit / module / examples / regression | endorsement_operations | Backend + QE |
| F0013-S0003 | AC1 | Unit / module / examples / regression | module_gl_dependency_and_coverage | Backend + QE |
| F0013-S0003 | AC2 | Unit / module / examples / regression | gl_property_projection_and_inverse | Backend + QE |
| F0013-S0003 | AC3 | Unit / module / examples / regression | triggers_and_retro_date | Backend + QE |
| F0013-S0003 | AC4 | Unit / module / examples / regression | ten_distinct_limit_bases | Backend + QE |
| F0013-S0003 | AC5 | Unit / module / examples / regression | form_identifier_and_wording_boundary | Backend + QE |
| F0013-S0003 | AC6 | Unit / module / examples / regression | per_person_structural_acceptance | Backend + QE |
| F0013-S0004 | AC1 | Unit / module / examples / regression | predicate_declarations | Backend + QE |
| F0013-S0004 | AC2 | PostgreSQL integration | installed_scoped_registry | Backend + QE |
| F0013-S0004 | AC3 | PostgreSQL integration | money_refusals_and_basis_mismatch | Backend + QE |
| F0013-S0004 | AC4 | PostgreSQL integration | distinct_basis_and_predicate_slots | Backend + QE |
| F0013-S0004 | AC5 | PostgreSQL integration | exact_money_readback_and_audit | Backend + QE |
| F0013-S0004 | AC6 | PostgreSQL integration | sys_fnd_temporal_regressions | Backend + QE |
| F0013-S0004 | AC7 | Unit / module / examples / regression | legacy_inventory_no_backfill | Backend + QE |
| F0013-S0005 | AC1 | Unit / module / examples / regression | consumer_constraint_stages | Backend + QE |
| F0013-S0005 | AC2 | Unit / module / examples / regression | missing_limit_unknown | Backend + QE |
| F0013-S0005 | AC3 | Unit / module / examples / regression | aggregate_not_occurrence | Backend + QE |
| F0013-S0005 | AC4 | Unit / module / examples / regression | malformed_vs_absent_money | Backend + QE |
| F0013-S0005 | AC5 | Unit / module / examples / regression | expected_forms_declaration | Backend + QE |
| F0013-S0005 | AC6 | Unit / module / examples / regression | scheduled_forms_complete_incomplete | Backend + QE |
| F0013-S0006 | AC1 | Unit / module / examples / regression | double_compile_reproducibility | Backend + QE |
| F0013-S0006 | AC2 | Unit / module / examples / regression | foundation_digest_lock | Backend + QE |
| F0013-S0006 | AC3 | Unit / module / examples / regression | projection_coverage | Backend + QE |
| F0013-S0006 | AC4 | PostgreSQL integration | atomic_idempotent_audited_install | Backend + QE |
| F0013-S0006 | AC5 | PostgreSQL integration | impact_against_foundation | Backend + QE |
| F0013-S0006 | AC6 | PostgreSQL integration | review_activation_concurrency | Backend + QE |
| F0013-S0006 | AC7 | PostgreSQL integration | rollback_retains_recorded_release | Backend + QE |
| F0013-S0007 | AC1 | Unit / module / examples / regression | production_iri_cedar_bridge | Backend + QE |
| F0013-S0007 | AC2 | Unit / module / examples / regression | time_kind_and_period_conventions | Backend + QE |
| F0013-S0007 | AC3 | Unit / module / examples / regression | name_kind_and_identity | Backend + QE |
| F0013-S0007 | AC4 | Unit / module / examples / regression | rdf_isomorphism_and_entailment | Backend + QE |
| F0013-S0007 | AC5 | Unit / module / examples / regression | ex_gl_001_outcomes | Backend + QE |
| F0013-S0007 | AC6 | Unit / module / examples / regression | engine_conformance_coverage_timings | Backend + QE |

## Test Strategy

- Developer-owned fast tests cover declared qualifier shape/reference/duplicate validation, normalization/digest compatibility, release-backed registry derivation, unknown basis membership and answer/value basis equality with unchanged legacy behavior.
- QE PostgreSQL integration uses the shipped ontology/fact-slot harness with a private migrated test database per test. Exercise actual scoped install/impact/review/activation/rollback and the existing HTTP commit/read boundary, including 422 reason propagation and zero-version-written assertions.
- Reproduction runs compile and compile --check for foundation and composed insurance-gl; exact output bytes and timings are captured. The semantic_examples, semantic_rdf --require, shared contract conformance and full engine suite are required regression evidence.
- Coverage uses real container-produced coverage data and changed executable lines against baseline 9cf9de4f817e4d1bdc415dae4f341492314fcfc0. The contract-owned coverage floor applies; retain raw JSON/XML and per-file calculation.
- UI/component/browser/accessibility/model/GPU tests are not applicable: there is no new screen, route, rendering, model, parser or extraction behavior. No production activation is performed.

## Developer-vs-QE Test Ownership

Backend owns runtime invariant tests. Architect owns schema/API/module declarations and source-generated contract/release artifacts. QE owns cross-service PostgreSQL proof, AC evidence mapping, examples/RDF verification and coverage. DevOps owns preflight and CI/deployability proof. Code Reviewer and Security independently interpret the resulting evidence at G3.

## Test Data / Fixtures

Synthetic only. Reuse OntologyWorld (two KBs plus second tenant) and committed foundation release. Read the installed composed release from its committed outputs. Teaching EX-PC/EX-GL/EX-ONT examples remain development data outside the frozen holdout. Use existing principal grants and trusted ontology resource rows; domain role classes confer no access.

## Happy / Edge / Error / Auth / Regression Cases

Valid basis/currency/decimal readback; separate basis and optional location slots; unknown code/uninstalled release; missing currency/basis, binary float, negative/over-scale amount; aggregate value on occurrence slot refused at FactAnswerPolicy. Denial occurs before slot resolution and remains non-disclosing. Install rollback injection/idempotency and activation review-digest/concurrency/rollback are real database checks. Absent limits remain distinct from malformed values and never become universal commit blockers.

## Risks And Mitigations

Foundation digest drift is caught by immediate --check. Recorded-release code lookup and rollback tests prevent fallback to active vocabulary. Basis equality must run after the existing missing-basis check and before version insertion. Authoritative stored qualifiers are loaded from database rows. Source-first F0011 generation prevents lost contract changes. Runtime faults pause edits and re-run unchanged failed commands only after preflight health is restored.

## Result

PASS — execution evidence and concrete bindings below; gate validation is recorded separately.

## Observed Test Bindings

| Story | AC | Observed proof | Result |
|---|---|---|---|
| F0013-S0001 | AC1 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0001_negative_compiles_are_stable` | PASS |
| F0013-S0001 | AC2 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0001_section23_inventory_and_references` | PASS |
| F0013-S0001 | AC3 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0001_negative_compiles_are_stable` | PASS |
| F0013-S0001 | AC4 | `engine/packages/brain-ontology/tests/test_f0013_modules.py (positive closure and fresh-root role replacement refusals)` | PASS |
| F0013-S0001 | AC5 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0001_roles_never_become_party_types` | PASS |
| F0013-S0001 | AC6 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0001_future_classes_have_no_runtime_surfaces` | PASS |
| F0013-S0001 | AC7 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0007_temporal_conventions_and_system_names; engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0001_negative_compiles_are_stable` | PASS |
| F0013-S0002 | AC1 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0002_relations_identifiers_and_product_composition; scripts/validation/tests/test_f0013_examples.py::test_declared_example_constraints` | PASS |
| F0013-S0002 | AC2 | `scripts/validation/tests/test_f0013_examples.py::test_owner_survives_ended_insured_role_on_production_graph; scripts/validation/tests/test_f0013_examples.py::test_policy_context_requires_its_own_account` | PASS |
| F0013-S0002 | AC3 | `scripts/validation/tests/test_f0013_examples.py::test_exact_production_query_rows_and_forbidden_rows; scripts/validation/tests/test_f0013_examples.py::test_supplied_policy_number_requires_issuer_scope` | PASS |
| F0013-S0002 | AC4 | `scripts/validation/tests/test_f0013_examples.py::test_exact_production_query_rows_and_forbidden_rows; scripts/validation/tests/test_f0013_examples.py::test_declared_example_constraints` | PASS |
| F0013-S0002 | AC5 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0002_relations_identifiers_and_product_composition; scripts/validation/tests/test_f0013_examples.py::test_exact_production_query_rows_and_forbidden_rows` | PASS |
| F0013-S0002 | AC6 | `scripts/validation/tests/test_f0013_examples.py::test_exact_production_query_rows_and_forbidden_rows` | PASS |
| F0013-S0002 | AC7 | `scripts/validation/tests/test_f0013_examples.py::test_declared_example_constraints` | PASS |
| F0013-S0003 | AC1 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0003_all_ten_bases_both_triggers_and_forms` | PASS |
| F0013-S0003 | AC2 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0003_all_ten_bases_both_triggers_and_forms; engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0006_projection_covers_properties_and_money_context` | PASS |
| F0013-S0003 | AC3 | `scripts/validation/tests/test_f0013_examples.py::test_declared_example_constraints` | PASS |
| F0013-S0003 | AC4 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0003_all_ten_bases_both_triggers_and_forms` | PASS |
| F0013-S0003 | AC5 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0003_all_ten_bases_both_triggers_and_forms; scripts/validation/tests/test_f0013_examples.py::test_declared_example_constraints` | PASS |
| F0013-S0003 | AC6 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_exact_money_readback_and_currency_remain_separate; scripts/validation/tests/test_f0013_examples.py::test_declared_example_constraints` | PASS |
| F0013-S0004 | AC1 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0004_manifest_declares_basis_and_optional_location; engine/packages/brain-ontology/tests/test_f0013_qualifier_authoring.py` | PASS |
| F0013-S0004 | AC2 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_registry_requires_installed_scoped_recorded_release` | PASS |
| F0013-S0004 | AC3 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_money_refusal_at_commit_writes_no_version; engine/tests/integration/test_f0013_gl_release.py::test_gl_currency_precision_is_exact_and_never_rounded` | PASS |
| F0013-S0004 | AC4 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_basis_membership_and_location_distinguish_slot_identity; engine/tests/integration/test_f0013_gl_release.py::test_gl_same_basis_is_one_slot_with_preserved_temporal_successors` | PASS |
| F0013-S0004 | AC5 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_exact_money_readback_and_currency_remain_separate` | PASS |
| F0013-S0004 | AC6 | `full engine regressions; engine/packages/brain-factslots/tests/test_f0013_qualifiers.py::test_no_declared_basis_keeps_static_money_compatibility` | PASS |
| F0013-S0004 | AC7 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_install_is_atomic_idempotent_and_reuses_foundation; legacy-slot-type-inventory.md` | PASS |
| F0013-S0005 | AC1 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0005_constraints_preserve_named_consumer_boundaries` | PASS |
| F0013-S0005 | AC2 | `scripts/validation/tests/test_f0013_examples.py::test_declared_example_constraints[EX-ONT-002-missing-limit]` | PASS |
| F0013-S0005 | AC3 | `scripts/validation/tests/test_f0013_examples.py::test_declared_example_constraints[EX-PC-008-aggregate-only]` | PASS |
| F0013-S0005 | AC4 | `scripts/validation/tests/test_f0013_examples.py::test_supplied_value_errors_are_not_missing_inputs; scripts/validation/tests/test_f0013_examples.py::test_supplied_money_requires_supported_iso_currency` | PASS |
| F0013-S0005 | AC5 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0005_constraints_preserve_named_consumer_boundaries` | PASS |
| F0013-S0005 | AC6 | `scripts/validation/tests/test_f0013_examples.py::test_declared_example_constraints[missing-scheduled-endorsement / complete-package]` | PASS |
| F0013-S0006 | AC1 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0006_reproducible_composed_and_unchanged_foundation; deployability-check.md` | PASS |
| F0013-S0006 | AC2 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0006_reproducible_composed_and_unchanged_foundation` | PASS |
| F0013-S0006 | AC3 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0006_projection_covers_properties_and_money_context` | PASS |
| F0013-S0006 | AC4 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_install_is_atomic_idempotent_and_reuses_foundation; engine/tests/integration/test_f0013_gl_release.py::test_gl_failed_and_denied_install_writes_no_release` | PASS |
| F0013-S0006 | AC5 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_review_activation_concurrency_and_rollback_preserve_slot_pin` | PASS |
| F0013-S0006 | AC6 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_review_activation_concurrency_and_rollback_preserve_slot_pin; unchanged F0012 activation suite` | PASS |
| F0013-S0006 | AC7 | `engine/tests/integration/test_f0013_gl_release.py::test_gl_review_activation_concurrency_and_rollback_preserve_slot_pin` | PASS |
| F0013-S0007 | AC1 | `scripts/validation/tests/test_f0013_examples.py::test_exact_production_query_rows_and_forbidden_rows; semantic_examples; semantic_rdf --require` | PASS |
| F0013-S0007 | AC2 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0007_temporal_conventions_and_system_names` | PASS |
| F0013-S0007 | AC3 | `engine/packages/brain-ontology/tests/test_f0013_modules.py::test_s0007_temporal_conventions_and_system_names` | PASS |
| F0013-S0007 | AC4 | `scripts/validation/tests/test_f0013_gl_rdf.py::test_s0007_rdf_roundtrip_and_validation_only_domain_range` | PASS |
| F0013-S0007 | AC5 | `scripts/validation/tests/test_f0013_examples.py::test_ex_gl_001_uses_production_predicate_without_changing_outcomes; generated concept index` | PASS |
| F0013-S0007 | AC6 | `full engine + conformance + changed-lines-final.json + measured compile/install timings` | PASS |
