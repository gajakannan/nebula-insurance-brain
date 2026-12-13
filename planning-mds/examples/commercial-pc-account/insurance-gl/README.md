# F0013 production-vocabulary Cedar Bridge cases

This synthetic development projection uses the composed `insurance-gl@1` release. It remains outside the frozen holdout. The original [records](../records.json), [source package](../source-package.md), illustrative graphs and historical expectations are preserved. The generator selects the same valid/known coordinate and attaches the exact source fact, assertion, evidence and commit references to every projected statement. It creates no new authoritative assertion, canonical commit, authorization grant or assessment.

[Production records](records.json), [Turtle](snapshot.ttl), [JSON-LD](snapshot.jsonld), [exact/forbidden query expectations](expected-results.yaml) and [counterfactual boundary snapshots](boundary-cases.json) provide F0013-S0002/S0005/S0007 proof. The [concept index](concept-index.md) links every new term's production definition to its owning feature/story, worked example, boundary and authoring contract.

The main graph has production insurance-core and foundation structural identities for policies, terms, accounts, programs and scoped domain roles. Non-GL coverages appear only as generic `insurance.coverage` identities needed by role-scope examples; no property/auto/umbrella module, product code or monetary semantics is invented. Only the two GL coverages receive qualified `gl:limit@v1` values. A money value is the datatype-property JSON carrier with amount, original currency and basis; the former illustrative Limit nodes are joined from their source rows and are not production entities. `urn:nebula:example:lineage:` and RDF statement reification are teaching annotations, not ontology predicates or access grants.

Policy numbers move from the historical policy row to the production term's scoped identifier. The issuer is joined from that term's source-backed Carrier role; equal numbers from Maple and Granite remain distinct. BOP and standalone GL use different product code values and coverage identities. Role reach queries retain their exact expected and forbidden rows; they describe source domain roles and execute no authorization engine. Owned-policy selection continues to work when its named-insured role is removed in the explicit counterfactual test.

The JSON boundaries execute only declared example checks. Missing limit and aggregate-only inputs pass structural checks and return `MISSING_INPUT` for the each-occurrence requirement, whose future F0065 outcome is `UNKNOWN`. A malformed supplied amount returns `INVALID_INPUT`. An occurrence retroactive date, multiple trigger/policy/account/program, and incomplete endorsement fail their specified example checks. Schedule-driven completeness distinguishes an absent scheduled endorsement from a complete package, and an unknown trigger yields `UNDETERMINED` rather than an invented missing form. Form numbers are identifiers only; no wording is stored. `PerPerson` is structurally valid; its documented future F0065 example is `NOT_APPLICABLE`, not an admission failure. The independent location-scoped endorsement leaves the other location unchanged.

Contextual policy, policy-term and program snapshots also execute the three declared minimums: a policy has a term, a term has a policy, and a program has an account. Each has a positive and a missing-link counterexample tied to its exact `example-validation` constraint ID. The policy-to-term minimum reads the declared derived inverse; the other two read asserted relations. These minima apply to their named entity contexts, so a GL coverage snapshot without a limit still passes structural validation.

Coverage-form counterexamples reject a missing scoped issuer/number identifier or missing edition. Two editions of one issuer/number give distinct teaching tuples; runtime entity resolution remains F0017. Only identifiers are shown, with no form wording.

The contextual `policy` input requires both a term and exactly one owning account. For a supplied `policy_number`, the counterfactual input uses the existing identifier carrier: `type: identifier`, `identifier_type: policy-number`, `scheme: carrier:<issuer-id>` and a non-empty `value`. This is the same issuer-qualified representation the production projection joins from the source Carrier role. Omission of a policy number remains allowed; a supplied bare number is malformed. Supplied money currency codes are checked against the [existing kernel alphabetic allowlist](../../../../engine/packages/brain-domain/src/brain_domain/data/iso4217-2026-01.txt), not only a three-letter pattern. An unsupported code is `INVALID_INPUT`, distinct from an absent limit's `MISSING_INPUT`.

Reproduce inside the `docker/contracts/Dockerfile` `semantic-validation` target:

```text
python scripts/validation/build_insurance_gl_examples.py
python scripts/validation/build_insurance_gl_examples.py --check
python scripts/validation/validate_semantic_examples.py
python scripts/validation/validate_semantic_rdf.py --require
python -m pytest scripts/validation/tests/test_f0013_examples.py scripts/validation/tests/test_f0013_gl_rdf.py
```

The F0013 approved feature plan (resolve its current location through the [feature registry](../../../features/REGISTRY.md)) and [ADR-0084](../../../architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md) own the semantics. F0014/F0065 consumer execution, F0017/F0018 canonical admission and F0034 projection remain their named downstream features. Actual observed execution results belong to the feature run evidence, separate from the illustrative outputs here.
