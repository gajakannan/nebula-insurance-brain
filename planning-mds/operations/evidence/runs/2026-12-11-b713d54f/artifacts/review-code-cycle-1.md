# Code Review Report — F0013-insurance-core-gl-ontology run 2026-12-11-b713d54f

Reviewer: Codex / independent Code Reviewer (G3).
Reviewed: 2026-12-12.
Review cycle: 1. Baseline: `9cf9de4f817e4d1bdc415dae4f341492314fcfc0`; head: `WORKTREE`.
Candidate: `ontrel:sha256-ca676e33bcae4e6654dd53c2a19ad09d748e8e6a710c61e83f631a1386cfe4bd`.

## Reviewed Files

Canonical changed-file set: `scm.diff_artifact = artifacts/diffs/changed-files.txt`; the manifest lists 85 scoped paths. I reviewed the raw PRD, all seven story AC/edge sections, approved feature-local assembly plan including R1–R9, ADR-0084, SOLUTION-PATTERNS, authored module declarations, source diffs, actual test bodies, generated-contract source changes, release manifest/projection, example generation/validation/query surfaces, and CI/Docker wiring.

Runtime/source anchors include:
- `engine/packages/brain-domain/src/brain_domain/{fact_answers,fact_slots,fact_values}.py` and packaged minor-unit data;
- `engine/packages/brain-factslots/src/brain_factslots/{answers,ports,predicates,resolution}.py`;
- `engine/packages/brain-persistence/src/brain_persistence/{fact_slots,ontology_releases}.py`;
- `engine/packages/brain-ontology/src/brain_ontology/{authoring,compiler}.py`;
- `engine/packages/brain-factslots/tests/test_f0013_qualifiers.py`, both F0013 ontology test files, and `engine/tests/integration/test_f0013_gl_release.py`;
- `scripts/validation/{build_insurance_gl_examples,insurance_gl_examples,validate_semantic_examples,validate_semantic_rdf}.py`, F0013 example/RDF tests and their authored boundary snapshots;
- authored schema/API sources and the F0011 delivery copies, `.github/workflows/ci-gates.yml`, `docker/contracts/Dockerfile`.

## Validation Artifacts

Reviewer-owned receipts under `artifacts/review-code-*` retain raw context, source/test reads, diffs, quality scans, risk and routing queries, independent tests and counterexamples. The independent final-image test selection ran with network disabled and no source bind mount: **99 passed**, zero skips, exit 0 (`artifacts/review-code-independent-focused-tests.txt`). Existing upstream RDF/pyparsing deprecation warnings remain warnings.

Source quality scans pass (no TODO/FIXME, lines over 120 characters, or files over 500 KB) on the changed runtime/example source selection.

Raw evidence inspected, rather than relying only on owner reports:
- `artifacts/test-results/engine-full.xml`: 2432 cases, three restore failures; `engine-bridge-restored-retry.xml`: the same three named tests pass unchanged, zero failures/skips. This supports 2432 reconciled final cases, not a claim that the first broad invocation passed.
- `gl-passing-final.xml`: 23/23 pass; `architect-settled-module-tests.xml`: 31/31; `examples-settled.xml`: 87/87; `architect-settled-rdf-tests.xml`: 1/1.
- `artifacts/test-results/conformance.json`: 604 cases / 1812 consumer results, no mismatches.
- `coverage-report.md`, `artifacts/coverage/changed-lines-final.json`, raw engine/example coverage paths and calculation method.
- `deployability-check.md` and actual CI/Docker diffs: both release checks and isolated semantic tooling remain present; no production activation is introduced.

Passing existing tests do not cover the counterexamples below.

## Severity-Ranked Findings

**Open counts: critical 1; high 0; medium 0; low 0.**

### CR-1 — Required declared example-validation checks are missing

**Severity:** critical. **Owner:** Backend Developer / example-validation owner.
**Locations:** `scripts/validation/insurance_gl_examples.py:26`, `:50`, `:58`, `:84`; `ontology/modules/insurance-core/module.yaml:975`, `:997`; `ontology/modules/general-liability/module.yaml:269`.

The validator claims to execute declared example checks but does not execute the existing `insurance.constraint.policy-has-account` minimum or `insurance.constraint.policy-number-scoped` malformed-identifier check. The contextual `policy` branch checks only `terms`; no policy-number input is recognized or checked. A supplied GL amount is checked against a currency syntax regex but not the declared ISO 4217 alphabetic membership requirement.

Raw requirements:
- F0013-S0002 AC2 says each policy belongs to exactly one account; the module already declares its presence requirement at `example-validation`.
- F0013-S0002 AC3 and its edge section require issuer-scoped policy identifiers and explicitly say a bare policy number without an issuer is malformed at example validation. The module's `policy-number-scoped` expression declares the same refusal.
- The GL `supplied-limit-well-formed` expression requires an ISO 4217 currency; S0005 distinguishes invalid supplied input from missing input.

Independent read-only offline reproduction is retained in `artifacts/review-code-counterexample.txt`:
1. `{"entity_kind":"policy","terms":["one"],"accounts":[]}` returns `structural: PASS`, no errors.
2. `{"entity_kind":"policy-term","policies":["one"],"policy_number":{"type":"identifier","value":"P-1"}}` returns `PASS`. The `policy_number` field is a proposed contextual probe, currently ignored; the defect is absence of any recognized negative-validation path/proof for the explicit requirement, not a claim that this field already has a documented contract.
3. A money value with amount `"1"`, currency `"ZZZ"`, and the valid each-occurrence basis returns `PASS / PRESENT`.

**Impact:** required malformed/missing inputs receive successful teaching outcomes, so the 46/46 AC adequacy claim is unsupported at these boundaries. These are offline checks; the runtime commit guard correctly rejects invalid currency, and no runtime authorization or canonical-admission change is requested.

**Remediation:** execute the existing contextual policy-account minimum; define and check the scoped policy-number example input using the existing identifier shape; enforce the existing pinned currency allowlist for supplied example money. Add meaningful positive/negative contextual cases and rerun the example/semantic gates, affected coverage and G2. Keep documented unknown-trigger `UNDETERMINED` package behavior and deferred F0017/F0018/F0014/F0065 runtime ownership intact.

## Non-Blocking Recommendations With Owner/Follow-up

None. CR-1 is a blocking finding, not a recommendation or waiver.

## Vertical-Slice Completeness

The implementation has the intended data → compile → install → registry → slot → commit → fresh read → rollback proof, including recorded-release qualification and temporal succession in one SINGLE slot. Generated frontend contract delivery has conformance/regression evidence; no UI behavior is part of this slice. No new route, grant, migration, AI execution, projection writer or production activation was found.

The offline example-validator seam is incomplete as described in CR-1.

## AC / Test Adequacy

| Story | Reviewer decision | Evidence / limitation |
|---|---|---|
| S0001 | PASS | §23 mapping, exact dependency/refusal, foundation reuse, role closure and fresh-root parent-replacement negatives are implemented and tested. |
| S0002 | REQUEST CHANGES | Relations/composition/issuer distinctions/ownership queries pass; required policy-account and bare-number example boundaries lack execution/proof (CR-1). |
| S0003 | PASS | Both triggers, all ten distinct basis values, form identifier/edition vocabulary and PerPerson applicability boundary are explicit; no form wording added. |
| S0004 | PASS | Release membership is pinned/scoped; basis is compared against stored qualifiers before write; exact GL precision/nonnegative rules preserve generic contracts; atomic readback and legacy compatibility tests exist. |
| S0005 | REQUEST CHANGES | Missing versus malformed limits and expected forms scenarios pass, but declared supplied-currency validity is not enforced by the example validator (CR-1). |
| S0006 | PASS | Reproducibility, immutable foundation declarations/digest, truthful party constraint tightening, atomic/idempotent install, denied install, reviewed/concurrent activation and rollback are exercised. |
| S0007 | implementation proof reviewed; final KG gate pending | Production-IRI query/RDF/example delivery, timing, conformance and code coverage have observed evidence. G7 reconciliation is an explicitly later lifecycle gate and has not passed at this review point. |

Tests generally assert behavior and durable state, including no-write refusals, preserved versions and exact/forbidden RDF rows. CR-1 demonstrates that a passing selected corpus is insufficient proof of all required negative boundaries.

## Architecture Compliance

Domain carriers, application policies and infrastructure adapters preserve inward dependencies. Stored qualifier identity is loaded by persistence and compared by the existing answer policy; no consumer reconstructs it from the active release. Added code membership is loaded from the requested installed release's code-value terms. The release-backed qualifier shape and new reason remain derived from authored contracts. Authoring constraints preserve role/party separation even with replaced parents. WHY markers explain non-obvious identity and basis logic; existing data-loader patterns are retained.

Reviewed dimensions: correctness (CR-1), architecture (pass), SOLID (pass), tests (CR-1), error handling (pass for runtime refusals), performance (bounded release preparation; one qualifier load per single-slot read, no introduced collection N+1), naming/readability (pass), AC mapping (CR-1), proportional design (pass). Tracker completion remains later PM ownership; no completion claim is made here.

### Knowledge-graph, risk and ownership review notes

Fresh routing lookup reports `index_completeness: stale`; the source/assembly plan schedules authored binding and symbol reconciliation at G7 after G6. I did not edit graph projections or claim this gate passed. `lookup --defines iso4217_minor_units` has no match in that pre-G7 index; raw source contains one implementation. `PredicateRowLike` lookup resolves its symbol; implementer routing has no explicit matches, so I verified the structural concrete `PredicateRow` and source/test call sites directly.

Diff-impact affected nodes:
`capability:factslot-identity-resolution`, `capability:foundation-ontology-release`, `capability:offline-contract-bundle`, `capability:semantic-example-validation`, `capability:typed-fact-answer`.

Risk scores in that order: **4/elevated, 4/elevated, 8/high, 3/routine, 4/elevated** (`artifacts/review-code-risk-compact.txt`). Offline contracts are hotspot rank 1 / score 1.00. Independent Code and Security review supplies the additional-reviewer lane. The graph flags primary-owner concentration for all five nodes; explicit primary-owner acknowledgement belongs in the operator approval/PR handoff before merge. No merge or closeout is approved by this report. File-count test-gap suggestions were assessed against actual coverage and conformance evidence; CR-1 identifies the substantive uncovered behavior. Co-change partners were inspected at the typed-answer/contract/runtime/CI boundaries.

## Coverage Verification

Raw rollup matches the report: authored **374/389 = 96.1439588689%**, generated **375/375 = 100%**, all changed executable Python **749/764 = 98.0366492147%**, zero unmeasured changed source paths. The denominator intersects git added spans with executable statement sets and separates generated models; raw engine/example execution sets are unioned. Coverage meets the stated 80% floor but does not substitute for missing behavioral cases. Recalculate affected evidence after CR-1 remediation.

## Result

**REQUEST CHANGES.**

CR-1 blocks this review cycle. Repair the existing example-validation obligations and independently re-review the resulting source and evidence. This report does not execute G3, approve G4, merge, publish or close out the feature.
