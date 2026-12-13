# Architect delivery handoff — F0013

Run: `2026-12-11-b713d54f`; canonical product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`.

Authored schemas now define one closed qualifier declaration shape in `ontology-module-authoring-v1`; the manifest references that installed definition. Code qualifiers require `code_of`, entity qualifiers require `range`, both require explicit `required`, and terms permit qualifiers only with a predicate. Slot-result schema adds `QUALIFIER_CODE_UNKNOWN`. The authored API documents `basis_qualifier_mismatch` through the existing open 422 `ProblemDetails.code`, without an invented rejection carrier or generated-file edits. F0011 generation passed with 131 artifacts (`test-results/architect-contract-generation.txt`).

Both runtime modules and composed request/compiled outputs are authored under `ontology/`. The settled release is `ontrel:sha256-ca676e33bcae4e6654dd53c2a19ad09d748e8e6a710c61e83f631a1386cfe4bd`. Module digests:

| Module | Digest |
|---|---|
| foundation@1 | `5a057c7a0e0c67acb34b6baad9b5c25fcf1da755984cf8f6288e33cbaf48f020` (unchanged) |
| insurance-core@1 | `c9ea5b8451501204933615c70df15a237f2b2e9fb5e6d74d6aa67821d33bf1f5` |
| general-liability@1 | `4e4121416114fcbdeedf25dbec7a388b7e6bd5b80a82e7d4782f4e60dfd09f0b` |

The new Underwriter class label is `Underwriter role` to avoid a foundation role-kind label collision, with identical semantic IRI/definition/parent. Qualified GL money projection entries declare basis/currency as required context, location optional, and a fact-slot money value vertex for the later F0034 writer. Global foundation bytes remain unchanged. Final compile evidence: `test-results/architect-settled-compile.txt`.

Architecture reconciliations are in the canonical assembly plan, ADR-0084, S0006 AC5, `g0-assembly-plan-validation.md` supplemental section and `artifacts/workstate.yaml` decisions on `plan-story-reconcile`. The GL-only negative/minor-unit guard preserves generic money semantics; truthful impact reports retain the authoring-only `foundation.party` constraint tightening while foundation declarations/digests are unchanged. Parallel production-IRI teaching folders preserve illustrative source/evidence history. Generated frontend contract artifacts are in scope under the path-class rule; no rendered UI behavior is added.

## Executed proof

| Runtime / selection | Result | Evidence |
|---|---|---|
| Ordinary engine container, `engine/packages/brain-ontology/tests/test_f0013_modules.py` | 31 passed | `test-results/architect-settled-module-tests.txt` and `.xml` |
| Semantic validation container, `scripts/validation/tests/test_f0013_gl_rdf.py` | 1 passed, 0 skips | `test-results/architect-settled-rdf-tests.txt` and `.xml` |
| Engine container, Ruff on both new test files | PASS | `test-results/architect-test-lint.txt` |

Module proofs cover the section-23 inventory and source references; role/party closure; future-vocabulary boundaries; policy/product/form/trigger/basis contracts; named completeness consumers; basis/location declarations; reproducible composed release and unchanged foundation outputs; projection completeness/context; temporal/name declarations; deterministic negative compiles for floating dependency, role/party overlap, missing time, copied foundation label and copied definition; closed installed qualifier schema and predicate-only declarations. RDF proof compares committed Turtle/JSON-LD isomorphism and verifies subclass/inverse statements plus validation-only domain/range export.

The initial module collection failed only because the engine image lacked optional RDF tooling (`test-results/architect-module-tests-first.txt`). DevOps restored a separate semantic validation image and reran the unchanged selection, yielding 20 passed (`test-results/architect-module-tests-restored.txt`). The RDF-only test was then moved to the root tooling suite so production engine tests gain no RDF dependency and no required proof is skipped. One upstream rdflib JSON-LD deprecation warning remains informational.

Integration, full-engine coverage, cross-language conformance, CI/deployability, independent G3 reviews and G4–G8 closeout are owned by their active lanes. This handoff does not claim those gates passed.

Final R7/R8 declaration proof adds all ten fresh-root role-parent replacement refusals (five known roles against party/organization), preserving positive ancestry and using the existing generic disjoint compiler. The final disjoint subject is foundation.party; earlier foundation.role impact receipts are historical. Five explicit example-stage minima cover policy terms, owning policy, program account and form identifier/edition; no new canonical enforcement or runtime identity producer. Runtime constraint count is18 (insurance-core13 + GL5); predicate count remains40.

R9 clarifies that same-basis values compete within one SINGLE slot under unchanged F0008/F0010 authorized temporal succession, preserving versions/one current value/no overlap. A second valid successor commit remains permitted; F0013 adds no blanket duplicate-value commit block or F0018 conflict orchestration. This is a documentation/test-expectation correction only, with the final compiled release unchanged.
