# F0013 Test Execution Report

Reviewer: Codex / Quality Engineer. Date: 2026-12-12. Run: `2026-12-11-b713d54f`.

## Commands Executed

All stack-specific checks ran in the repository's engine/node/semantic validation containers. Exact commands and exit codes are in commands.log. Raw stdout, JUnit, conformance and coverage are under artifacts/. G1 and the subsequent Docker CLI/bridge preflight receipts precede the affected executions.

## Pass/Fail Counts

| Lane | Observed final passing cases | Evidence |
|---|---:|---|
| Engine regression baseline, reconciled unchanged restore retries | 2432 | engine-full.xml + engine-bridge-restored-retry.xml |
| Refreshed Module | 31 | artifacts/test-results/architect-settled-module-tests.xml |
| Refreshed GL PostgreSQL | 23 | artifacts/test-results/gl-passing-final.xml |
| Refreshed Examples | 95 | artifacts/test-results/examples-g3-remediation.xml |
| Refreshed RDF | 1 | artifacts/test-results/architect-settled-rdf-tests.xml |
| Frontend Vitest | 60 | artifacts/test-results/frontend-test.txt |
| Frontend contract runtime | 19 | artifacts/test-results/frontend-contracts-test.txt |
| Shared conformance corpus | 604 cases / 1812 consumer results | artifacts/test-results/conformance.json |

Focused selections overlap the full regression set; these rows are not summed. Every selected test has a passing final outcome and zero skips. Refreshed module and GL selections cover declaration changes made after the broad baseline run without repeating unrelated passing tests.

## Skipped Tests And Rationale

None in the executed selections. UI/browser/theme visual and AI/model execution have no changed behavior in this feature. Generated frontend contracts are explicitly in scope and independently validated. F0014/F0017/F0018/F0034/F0065 runtime consumers remain future owners; their teaching outcomes are labeled examples, not claims of executing those consumers.

## Raw Test Artifact Paths

- artifacts/test-results/engine-full.xml
- artifacts/test-results/engine-bridge-restored-retry.xml
- artifacts/test-results/ajv-results.json
- artifacts/test-results/python-results.json
- artifacts/test-results/conformance.json
- artifacts/coverage/changed-lines-final.json
- artifacts/test-results/architect-settled-module-tests.xml
- artifacts/test-results/gl-passing-final.xml
- artifacts/test-results/examples-g3-remediation.xml
- artifacts/test-results/architect-settled-rdf-tests.xml

## Failed / Retried Command History

The first G0 attempt found evidence-format omissions, repaired before the ordered retry passed. The initial GL impact assertion was reconciled to truthful authoring-constraint tightening with unchanged foundation declarations, then passed. RDF tools were absent from the first module runtime; DevOps restored the declared semantic validation tools and the unchanged selection passed before the RDF-only test moved to the tooling lane.

The broad engine run had three existing backup/restore failures: the application validation image lacked the operator Docker CLI. A restored CLI/socket probe passed; an unchanged retry then exposed Docker Desktop localhost forwarding. The repository's existing BRAIN_RESTORE_NETWORK hook, parent bridge network and scoped DNS test environment restored connectivity. The exact same three tests then passed without product or test edits. All attempts remain in durable raw artifacts. No runtime failure is waived or counted as a product pass without its successful retry.

QA also challenged role-parent replacement in a fresh history root and explicit relationship minima. Architect reconciled those approved requirements declaratively, added focused refusals/positive boundaries and regenerated the candidate. The latest module/GL/example results listed above supersede older candidate-specific results.

An additional same-basis test initially assumed that a second valid commit must be rejected. Architect R9 clarified that F0013 preserves the existing authorized temporal succession contract: competing values use one SINGLE slot and remain distinct nonoverlapping recorded-time versions. The corrected test proves identity, preserved history and one current version; no runtime guard was added to satisfy the mistaken assumption. The final GL selection passes in full. Scoped lint string-length issues were repaired before the final style check passed.

G3's first independent review found missing contextual example checks for a policy's account, issuer-scoped policy numbers and ISO currency membership (CR-1). Three named regression tests reproduced all three failures before repair; their red results remain in examples-g3-regressions-before.txt/XML and the original review is preserved as artifacts/review-code-cycle-1.md. The example owner enforced the existing declarations and identifier/currency resources, added positive and negative snapshots, and reran the complete affected example/semantic selection. The refreshed passing selection above is the post-repair evidence. Runtime engine code and the composed release did not change in this repair. Independent corrected review and ordered G3 validation are separate from this QE verdict.

## AC Coverage Result

46/46 ACs have observed proof. The machine-readable mapping is artifacts/test-results/ac-proof-map.json. S0006 distinguishes unchanged foundation definitions/digest from the truthfully reported authoring-only disjoint constraint tightening. No new route, grant, migration or production tenant activation is claimed.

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

## Result

PASS. No unresolved blocking QE issue or coverage waiver.
