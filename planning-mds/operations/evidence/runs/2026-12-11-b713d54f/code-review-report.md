# Code Review Report — F0013-insurance-core-gl-ontology run 2026-12-11-b713d54f

Reviewer: Codex / independent Code Reviewer (G3).
Date: 2026-12-12. Review cycle: initial review plus **one corrected pass**.
Baseline: `9cf9de4f817e4d1bdc415dae4f341492314fcfc0`; head: `WORKTREE`.
Ontology candidate: `ontrel:sha256-ca676e33bcae4e6654dd53c2a19ad09d748e8e6a710c61e83f631a1386cfe4bd`.
Corrected example helper SHA-256: `8dc4dfa0032a2d0aea1b07c1ba1fb4f0309c0f80858c17911cf925287a9e4e01`.

## Reviewed Files

Canonical changed-file set: `scm.diff_artifact = artifacts/diffs/changed-files.txt` (85 scoped paths in the manifest). I independently reviewed the raw PRD, all seven story AC/edge sections, approved feature-local assembly plan including R1–R9, ADR-0084 and SOLUTION-PATTERNS; actual source diffs, module declarations, test bodies, authored contract changes, release manifest/projection, example generation/validation/query surfaces, and CI/Docker wiring.

Source/test groups reviewed:
- `engine/packages/brain-domain/src/brain_domain/fact_answers.py`, `engine/packages/brain-domain/src/brain_domain/fact_slots.py`, `engine/packages/brain-domain/src/brain_domain/fact_values.py`, package-data declaration and minor-unit snapshot.
- `engine/packages/brain-factslots/src/brain_factslots/answers.py`, `engine/packages/brain-factslots/src/brain_factslots/ports.py`, `engine/packages/brain-factslots/src/brain_factslots/predicates.py`, `engine/packages/brain-factslots/src/brain_factslots/resolution.py`, qualifier tests and memory-store adaptation.
- `engine/packages/brain-persistence/src/brain_persistence/fact_slots.py`, `engine/packages/brain-persistence/src/brain_persistence/ontology_releases.py`.
- `engine/packages/brain-ontology/src/brain_ontology/authoring.py`, `engine/packages/brain-ontology/src/brain_ontology/compiler.py`, both F0013 ontology test files, `engine/tests/integration/test_f0013_gl_release.py`.
- `ontology/modules/insurance-core/module.yaml`, `ontology/modules/general-liability/module.yaml`, `ontology/releases/insurance-gl/1/manifest.json`, `ontology/releases/insurance-gl/1/normalized.json`, `ontology/releases/insurance-gl/1/projection-mapping.json`, `ontology/releases/insurance-gl/1/release.ttl`, `ontology/releases/insurance-gl/1/release.jsonld`.
- Authored schema/API sources, F0011 case inventories and generated Python/frontend/bundle deliveries.
- `scripts/validation/build_insurance_gl_examples.py`, `scripts/validation/insurance_gl_examples.py`, `scripts/validation/validate_semantic_examples.py`, `scripts/validation/validate_semantic_rdf.py`, F0013 example/RDF tests, boundary cases, query expectations, lineage and concept documentation.
- `.github/workflows/ci-gates.yml`, `docker/contracts/Dockerfile` and supporting delivery documentation.

## Validation Artifacts

Reviewer-owned `artifacts/review-code-*` receipts retain raw requirements, source/test reads, diffs, quality scans, routing/risk queries and executions.

Independent executions:
- Initial final-image offline selection: **99 passed**, zero skips, exit 0 (`artifacts/review-code-independent-focused-tests.txt`). This selection preceded the CR-1 repair and did not prove its missing boundaries.
- Corrected frozen-source selection in the existing validation runtime with a source bind and network disabled: **107 passed**, zero errors/failures/skips, exit 0 (`artifacts/review-code-corrected-focused-tests.txt` and XML).
- **13 independently asserted corrected inputs pass**, including all three original counterexamples, valid contextual policies/scoped numbers/USD money, optional number omission, missing limit, preserved unknown-trigger UNDETERMINED behavior, empty carrier suffix, wrong identifier type and string/null numbers (`artifacts/review-code-corrected-counterexamples.txt`). The executed helper hash matches `artifacts/examples-g3-source-freeze.json`.
- Source-quality scans pass, including the corrected helper: no TODO/FIXME, lines exceeding 120 characters, or files exceeding 500 KB.

Raw owner evidence inspected:
- `engine-full.xml`: 2432 cases and three restore failures; `engine-bridge-restored-retry.xml`: the same three named tests pass unchanged. This supports 2432 reconciled final outcomes; it does not turn the first broad invocation into a passing command.
- `gl-passing-final.xml`: 23/23; `architect-settled-module-tests.xml`: 31/31; `architect-settled-rdf-tests.xml`: 1/1.
- Postrepair `examples-g3-remediation.xml`: 95 passing cases, with initial three expected failures preserved in `examples-g3-regressions-before.txt`/XML.
- `artifacts/test-results/conformance.json`: 604 cases / 1812 consumer results, no mismatches.
- Postrepair raw coverage rollup and synchronized `coverage-report.md`.
- CI/Docker source, refreshed `deployability-check.md` and raw `artifacts/devops-no-bind-remediation-proof.json`: corrected cold image runs offline as UID 1000 without a source bind; both release checks, generation, structural/RDF checks and all three named regression tests exit 0. This packaged evidence is distinct from my independent source-bind execution; the inspected `artifacts/g2-remediation-gate.log` records the root-coordinated refreshed G2 validator PASS.

## Severity-Ranked Findings

**Open counts: critical 0; high 0; medium 0; low 0.**
**Historical counts: critical 1, resolved in the one corrected pass.**

### CR-1 — Resolved: required declared example checks were missing

Initial report: `artifacts/review-code-cycle-1.md`. Initial reproduction: `artifacts/review-code-counterexample.txt`.

The initial validator accepted a policy with a term but no account, had no scoped policy-number malformed-input check, and accepted a supplied `ZZZ` money currency. These contradicted F0013-S0002 AC2/AC3 and its bare-number edge, `insurance.constraint.policy-has-account` / `policy-number-scoped` (`ontology/modules/insurance-core/module.yaml:975`, `:997`), and the supplied-money ISO requirement (`ontology/modules/general-liability/module.yaml:269`). The original `policy_number` probe was deliberately a proposed contextual field; the defect was the absent recognized execution/proof path.

Corrected source:
- `scripts/validation/insurance_gl_examples.py:70` validates both term and account links for a contextual policy.
- `:81` checks a supplied policy number against the existing identifier schema and its existing carrier-scoped policy-number meaning; an omitted number remains optional.
- `:20` and `:53` load and enforce the kernel's existing pinned alphabetic currency resource, keeping root validation independent of engine-package imports.

The named positive/negative regression tests and authored boundary cases cover each obligation. The single independent corrected pass verifies all original counterexamples now return `FAIL / INVALID_INPUT` with their stable reasons; valid and documented missing/unknown cases retain their expected results. No engine, ontology, contract or canonical-admission semantics were changed during this repair. **CR-1 is closed; no critical finding persists.**

## Non-Blocking Recommendations With Owner/Follow-up

None.

## Vertical-Slice Completeness

The intended data → compile → install → registry → slot → commit → fresh read → rollback slice has meaningful proof. Qualifier membership follows the recorded release, and same-basis commits preserve temporal successors in one SINGLE slot. Generated frontend contract delivery has conformance/regression evidence; this feature adds no UI behavior.

The corrected offline example seam now executes the reviewed contextual obligations. No new route, grant, migration, AI execution, AGE writer or production activation was found. F0014/F0017/F0018/F0034/F0065 runtime consumers remain their declared future owners.

## AC / Test Adequacy

| Story | Code-review decision | Observed basis |
|---|---|---|
| S0001 | PASS | §23 mapping, exact dependencies and refusal, foundation reuse, role closure and all fresh-root role-parent replacement negatives. |
| S0002 | PASS | Policy/term/account/program relations, issuer distinctions, product composition, submission and endorsement examples; corrected policy-account and bare-number negatives now execute and pass. |
| S0003 | PASS | Both triggers, ten distinct basis values, inverse/form/edition vocabulary, no form wording, PerPerson applicability boundary. |
| S0004 | PASS | Scoped/pinned release membership, stored-basis comparison before write, exact GL precision/nonnegative refusals, readback and legacy/generic compatibility. |
| S0005 | PASS | Missing versus malformed input, corrected ISO currency validity and expected/received forms examples preserve named-consumer boundaries. |
| S0006 | PASS | Reproducible release, immutable foundation declarations/digest, truthful party constraint tightening, atomic/idempotent and denied installs, reviewed/concurrent activation and rollback. |
| S0007 | PASS for reviewed code/test adequacy | Production-IRI exact/forbidden queries, RDF, retained EX-GL outcomes, conformance, coverage and measured compile/install evidence. Final KG reconciliation is explicitly the later G7 gate. |

Actual tests assert no-write refusals, durable readback, distinct basis identity, preserved versions and exact/forbidden RDF rows. Fresh-root role negatives avoid prior history masking the compiler guard. The corrected tests demonstrate pre-fix failures and post-fix success. No browser or AI behavior changed.

## Architecture Compliance

Domain carriers, application policies and infrastructure adapters preserve inward dependencies. Persistence loads authoritative qualifier rows; the existing answer policy compares them before any version write. The registry uses code values from each requested installed release, rather than falling back to active selection. Authored contracts remain the source of generated delivery. Authoring constraints preserve role/party separation with replaced parents. Rationale comments explain non-obvious identity/basis rules.

All review dimensions were assessed: correctness, clean boundaries, SOLID, behavioral tests/coverage, error handling, performance, naming/readability, AC mapping and proportional design. The repaired correctness/test finding is resolved. No introduced collection N+1, unbounded runtime query, swallowed error or architectural blocker was identified; the qualifier load is attached to a single-slot read.

### Knowledge graph, risk and ownership

Diff-impact affected nodes:
`capability:factslot-identity-resolution`, `capability:foundation-ontology-release`, `capability:offline-contract-bundle`, `capability:semantic-example-validation`, `capability:typed-fact-answer`.

Risk scores in that order are **4/elevated, 4/elevated, 8/high, 3/routine, 4/elevated** (`artifacts/review-code-risk-compact.txt`). Offline contracts are hotspot rank 1 / score 1.00. Code and Security are independent reviewer lanes; source-count test-gap hints were assessed against actual coverage/conformance, and co-change partners were inspected at the typed-answer/contract/runtime/CI boundaries. Primary-owner concentration is flagged on all five nodes; explicit primary-owner acknowledgement remains part of the operator approval/PR handoff before merge, which this role report does not perform.

The fresh pre-G7 routing lookup reports `index_completeness: stale`. The approved plan explicitly schedules authored bindings, symbols and decision reconciliation at G7 after G6. I did not mutate projections or claim G7 passed. New `iso4217_minor_units` and `currency_codes` definitions are absent from that pre-G7 index; raw source has the reviewed implementations. `PredicateRowLike` resolves but has no explicit routed implementers, so its structural `PredicateRow` and actual call sites were inspected directly. G7 remains required before final feature closeout.

## Coverage Verification

The postrepair raw `artifacts/coverage/changed-lines-final.json` reports:
- Authored: **388/404 = 96.0396039604%**.
- Generated Python: **375/375 = 100%**.
- All changed executable Python: **763/779 = 97.9460847240%**.
- Unmeasured changed source paths: **0**.

These match the synchronized report table (96.04% / 100% / 97.95%). The calculation intersects added-line spans with executable statement sets, separates generated models and unions recorded engine and example execution. All relevant scopes meet the 80% floor; behavioral adequacy is independently established above.

## Result

**APPROVED.**

The one corrected pass resolves CR-1 with zero remaining code-review findings. This is the Code Reviewer verdict for the frozen source, not a merge, release or closeout action. Refreshed G2 has an inspected validator PASS. Security completion, root-coordinated G3, operator G4 approval and later G7 reconciliation remain their ordered lifecycle steps; this report does not claim those later steps have already passed.
