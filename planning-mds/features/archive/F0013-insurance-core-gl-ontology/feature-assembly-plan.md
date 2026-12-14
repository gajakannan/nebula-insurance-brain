# Feature Assembly Plan — F0013: Insurance Core GL ontology

**Created:** 2026-12-12
**Author:** Claude / Architect
**Status:** Phase B approved 2026-12-12 by operator token `approve-phase-b` (R1–R3 confirmed); re-approved 2026-12-12 in Phase B rework run `2026-12-11-55bce0f4` by operator token `approve-phase-b` (R4, answer-boundary basis check)
**Plan Run:** 2026-12-11-f7db6927 (A+B, new); drift-reconcile remediation in feature run `2026-12-13-bc44f6c0` (see the section before the Knowledge-Graph Binding Plan)
**Requirements:** Phase A approved 2026-12-12 (operator reply `approve phase a`); seven stories, 46 ACs; G1 decisions D1–D4; assumptions A1–A10.
**Governing design:** [ADR-0084](../../../architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md) (Proposed), on the as-built [ADR-0081](../../../architecture/decisions/ADR-0081-foundation-ontology-authoring-and-release-runtime.md) runtime.

## Overview

Author two modules on `foundation@1`, compile and commit the composed `insurance-gl@1` release, and extend the shipped runtime by one additive capability: declared qualifiers on release-backed predicates, with two resolution rules for money bases. Everything else reuses F0012: compile, install, impact report, review, activation and the `ontology_release` authorization. No HTTP route, screen, migration, model call or new grant is added.

Design inputs in this folder:

- [insurance-core-module-design.yaml](insurance-core-module-design.yaml) — 72 terms, 8 constraints, 21 `ins` predicates.
- [general-liability-module-design.yaml](general-liability-module-design.yaml) — 17 terms, 5 constraints, 4 `gl` predicates.

Both compile with the shipped compiler into a byte-identical composed release on `--check` (plan-time trial; log in the plan run's `artifacts/test-results/phase-b-trial-compile.json`).

## Build Order

| Step | Scope | Stories | Depends on |
|---|---|---|---|
| 1 | Qualifier declarations: authoring field, normalization, manifest, registry, resolution rules | S0004 AC1–AC3 | F0012 runtime |
| 2 | Insurance-core module content and its example constraints | S0001, S0002 | Step 1 (for the authoring schema only) |
| 3 | General-liability module, money predicates with qualifiers, completeness and expected-forms constraints | S0003, S0005, S0004 AC4 | Steps 1–2 |
| 4 | Compile and commit `ontology/releases/insurance-gl/1/`; foundation `--check` unchanged | S0006 AC1–AC3 | Steps 2–3 |
| 5 | PostgreSQL proof: install, impact, review, activation, rollback; registry resolution, refusals and commits | S0006 AC4–AC7, S0004 AC2–AC6 | Step 4 |
| 6 | Examples on production IRIs, RDF, legacy inventory, coverage | S0002 snapshots, S0005 AC2–AC6, S0007, S0004 AC7 | Steps 4–5 |

## Existing Code (Must Be Modified)

| Path | Change |
|---|---|
| `planning-mds/schemas/ontology-module-authoring-v1.schema.json` (+ bundled copy under `engine/packages/brain-contracts/.../resources/v1/`) | Optional `qualifiers` array on terms: `{name, value_type: code\|entity_ref, required, code_of\|range}`; allowed only with `predicate` |
| `planning-mds/schemas/ontology-release-manifest-v1.schema.json` (+ bundled copy) | Closed item shape for `predicates[].qualifiers` |
| `planning-mds/schemas/fact-slot-resolution-result-v1.schema.json` (+ bundled copy, generated models, OpenAPI) | Add `QUALIFIER_CODE_UNKNOWN` (slot resolution) |
| `planning-mds/api/brain-api.yaml` | Document `basis_qualifier_mismatch` in the existing commit operation's 422 response description; preserve the shared `ProblemDetails` shape and existing lowercase reason mapping (G0 clarification AR-M1) |
| `schemas/contracts/v1/**`, `engine/packages/brain-contracts/src/brain_contracts/resources/v1/**`, `engine/packages/brain-contracts/src/brain_contracts/generated/contracts_v1.py` | Regenerate from authored schemas/API through `scripts/contracts/generate.py`; no manual generated edits. Models widen only for authored schema changes; the API answer reason remains a `ProblemDetails.code` string, not a new generated enum |
| `engine/packages/brain-ontology/src/brain_ontology/authoring.py` | Validate qualifiers: names unique, `code_of` resolves to a class, `range` resolves for `entity_ref` |
| `engine/packages/brain-ontology/src/brain_ontology/compiler.py` | Normalize qualifiers only when present (foundation digest unchanged); emit them in manifest predicate entries |
| `engine/packages/brain-factslots/src/brain_factslots/predicates.py` | `contract_from_row` builds `QualifierSpec`s from the row's normalized qualifiers |
| `engine/packages/brain-persistence/src/brain_persistence/ontology_releases.py` | `predicates()` selects `normalized->'qualifiers'` and the release's code values per `code_of` class |
| `engine/packages/brain-factslots/src/brain_factslots/resolution.py`, `engine/packages/brain-domain/src/brain_domain/fact_slots.py` | `SlotReason.QUALIFIER_CODE_UNKNOWN` check before any slot is created |
| `engine/packages/brain-factslots/src/brain_factslots/ports.py`, `engine/packages/brain-persistence/src/brain_persistence/fact_slots.py` | `StoredSlot.qualifiers`; `slot()` loads the slot's `fact_slot_qualifier` rows |
| `engine/packages/brain-factslots/src/brain_factslots/answers.py`, `engine/packages/brain-domain/src/brain_domain/fact_answers.py` | `FactAnswerPolicy.canonical_value` rejects a money value whose `basis` differs from the slot's `basis` qualifier with `AnswerReason.BASIS_QUALIFIER_MISMATCH`, after `BASIS_REQUIRED` and before any write |
| `scripts/contracts/sources.yaml` | Updated source hashes for the three widened schemas |
| `scripts/validation/validate_semantic_examples.py`, `validate_semantic_rdf.py`, plus the scoped GL fixture generator/validator | Validate GL-owned Cedar Bridge and interchange cases on production IRIs in the parallel `insurance-gl` teaching bundle, preserving historical illustrative source rows and lineage |
| `planning-mds/examples/commercial-pc-account/insurance-gl/**` and `planning-mds/examples/neurosymbolic-gl/insurance-gl/**`, `planning-mds/examples/README.md` | Parallel production-IRI GL teaching fixtures and generated snapshots, linked to original illustrative records; concept/example index entries |

## New Files

| Path | Purpose |
|---|---|
| `ontology/modules/insurance-core/module.yaml`, `changes.yaml` | From the design file; no change records in version 1 |
| `ontology/modules/general-liability/module.yaml`, `changes.yaml` | From the design file plus D3 qualifiers |
| `ontology/releases/insurance-gl/1/release.yaml` + five compiled outputs | Composed release request and committed outputs |
| `engine/packages/brain-ontology/tests/test_f0013_*.py`, `engine/tests/integration/test_f0013_*.py` | Unit and PostgreSQL proofs |
| `planning-mds/features/F0013-insurance-core-gl-ontology/legacy-slot-type-inventory.md` | S0004 AC7 |
| Example fixtures under `planning-mds/examples/commercial-pc-account/insurance-gl/` | Production-IRI GL-owned worked and boundary cases, including incomplete package and occurrence-with-retro-date; original illustrative examples retain their labeled history |

## Step 1 — Qualifier Declarations (S0004 AC1–AC3)

Add the optional field end to end. The qualifiers of `gl:limit@v1`, `gl:deductible@v1` and `gl:retention@v1` are `basis` (required, `code_of: insurance.limit-basis`) and `location` (optional, `entity_ref`, range `insurance.location`). Two boundaries (rework run `2026-12-11-55bce0f4`):

- **Slot resolution:** existing key/contract checks, `canonical_qualifiers`, then `QUALIFIER_CODE_UNKNOWN` (code value not in the slot's release).
- **Commit, in `FactAnswerPolicy.canonical_value`:** `parse_answer` (including `BASIS_REQUIRED`), then `BASIS_QUALIFIER_MISMATCH` when the value's basis differs from the slot's stored `basis` qualifier. The store must load qualifiers for this check.

Regression tests (unit and PostgreSQL):

- an aggregate-basis value committed to an each-occurrence slot is rejected with `BASIS_QUALIFIER_MISMATCH` and no version row;
- a matching basis commits;
- a missing basis is still `BASIS_REQUIRED`;
- a slot whose contract declares no `basis` qualifier (`sys`, `fnd`, legacy) is unchanged;
- the API returns the new reason through the existing fact-answer rejection mapping. Prove `compile --check ontology/releases/foundation/1/release.yaml` is unchanged and the F0007/F0008/F0012 suites pass (S0004 AC6).

### G0 contract reconciliation (feature run `2026-12-11-b713d54f`)

Independent plan-review run `2026-12-11-20ef65d0` returned READY with medium clarification AR-M1. The current commit route catches `FactAnswerRejected` in `engine/apps/api/src/brain_api/routes/facts.py` and passes its lowercase `code` to `FactAnswerRejectedApiError` in `engine/apps/api/src/brain_api/errors.py`. That error emits the existing 422 `ProblemDetails` with no detail. The contract source is the response description of `POST /facts/{factSlotId}/commit` in `planning-mds/api/brain-api.yaml`; its `ProblemDetails.code` is an open lowercase string under `planning-mds/schemas/problem-details.schema.json`. There is no existing answer-rejection enum in `fact-answer-v1` or in the bundled OpenAPI. The bundled `BASIS_REQUIRED` enum is the **slot-resolution** result schema and must not receive the answer-only mismatch reason.

Implement the approved `AnswerReason.BASIS_QUALIFIER_MISMATCH` behavior in the domain/policy, document public `basis_qualifier_mismatch` at the authored API source, then regenerate root/package OpenAPI, digest manifests and schema-derived models. No new rejection carrier, new route or change to `ProblemDetails` is needed. This corrects the destination of the approved reason; R4's enforcement boundary and wire behavior are unchanged.

ADR-0079 compatibility classification:

| Change | Classification and acceptance |
|---|---|
| Optional authoring `qualifiers` field | Additive authoring widening; omit absent normalized fields and prove foundation@1 byte identity |
| Closed manifest qualifier item shape | Existing foundation emits `qualifiers: []`, so its accepted output is unchanged. This constrains only the newly introduced declaration capability; preserve all historical manifests and add positive/negative F0011 conformance cases. Do not tighten the shared empty-array case |
| `QUALIFIER_CODE_UNKNOWN` in `fact-slot-resolution-result-v1` | Additive result reason for newly declared release code qualifiers; regenerate models and exercise all installed source-gated consumers |
| `BASIS_QUALIFIER_MISMATCH` / public lowercase API code | New refusal for a newly introduced basis-qualified GL contract, through the existing open `ProblemDetails.code` string. No answer-carrier schema widening or enum exists to edit. `sys`, `fnd` and legacy behavior remain unchanged |

The Backend Developer owns runtime changes; the Architect owns authored schemas/API and regeneration semantics. QE verifies source generation, round trips and F0007/F0008/F0012 regressions; Security verifies that refusals stay after authorization and write no version.

### G0 supplement — GL-only amount constraints

> **Superseded 2026-12-13 by RM-02** (drift-reconcile run `2026-12-13-bc44f6c0`): the guard now keys on any money contract that declares a `basis` qualifier, which for `insurance-gl@1` is exactly the three GL predicates below. The rest of this binding (ordering, snapshot, no rounding) is unchanged.

Runtime inspection found that generic `canonical_money` deliberately accepts negative values and arbitrary fractional precision; existing tests preserve that behavior. S0004 AC3 and its scale edge already require stricter GL values. Preserve generic/static/foundation/legacy contracts and implement the accepted GL rule at the new qualified GL answer boundary only:

1. Run existing `parse_answer` first, retaining its conversion, amount, currency and `BASIS_REQUIRED` precedence.
2. For a present money value whose contract is one of `gl:limit@v1`, `gl:deductible@v1`, `gl:retention@v1` and declares a `basis` qualifier, reject an exact negative amount or precision exceeding a numeric ISO 4217 minor-unit declaration with existing `AnswerReason.DECIMAL_INVALID` (public `decimal_invalid`).
3. Then apply `BASIS_QUALIFIER_MISMATCH` as already approved; no version is written on either refusal and current authorization precedes both.

Use a checked-in, source-digested SIX List One `CcyMnrUnts` snapshot; numeric values are scales, `N.A.` is null and introduces no invented decimal-scale restriction. Retain the shipped alphabetic code allowlist; a new data snapshot does not activate a new currency. Validate exact canonical values without quantization or rounding (insignificant trailing zeros preserve the same value). No runtime network calls. Backend owns the pure guard/local-data loader; Architect owns this semantic classification; QE proves negative, two/zero/three-digit scales, unknown/no-declared-scale behavior and generic compatibility. This fills an implementation binding for approved requirements and introduces no new business rule or reason code.

The narrow foundation-reuse guard also exposed a preferred-label collision in the approved design: class `insurance.underwriter` and shipped code `foundation.role-kind.underwriter` both said `Underwriter`. The runtime class uses the disambiguated preferred label **Underwriter role**, preserving its IRI, definition and `foundation.role` parent. Labels do not establish identity. The composed dependency pins are recomputed; foundation@1 remains byte-identical.

## Step 2 — Insurance-Core Content (S0001, S0002)

Copy the design file with the reconciliations in this primary plan. Add a §23 mapping table to the module header or test (S0001 AC2). Negative fixtures cover a range dependency, a duplicated foundation term, a role class under `foundation.party` or `foundation.organization` after replacing its role parent (fresh root with foundation-only history, refused by the `authoring` disjoint constraint) and a missing `temporal_kind`. The disjoint declaration targets `foundation.party` and names `foundation.role` plus the five known insurance role classes, so a removed role parent cannot evade it; no generic compiler/schema construct is added. Example snapshots cover EX-PC-002/003/005/016/019/020 rows on production IRIs.

Declare five existing-requirement example minimums: `insurance.constraint.policy-has-term`, `term-has-policy`, `program-has-account`, `form-has-identifier`, `form-has-edition`. Each is `minCardinality: 1` at `example-validation`, consumed by the semantic-examples gate. Policy-to-terms uses its derived inverse `insurance.policy.term` with `RELATIONSHIP` cardinality, no stored predicate, and inferred data basis `nebula-tbox-subset/v1`; the other four minimums use asserted data. Positive/missing-link contextual snapshots prove the policy/term/program rules. Coverage-form issuer/number/edition tuples prove required edition and distinct editions; no F0017 identity producer is implemented. The existing canonical-admission maximums remain unchanged. Runtime insurance-core has 13 constraints (the eight design constraints plus these five); GL has five, for 18 total.

## Step 3 — General-Liability Content (S0003, S0005)

Copy the design file and add the D3 qualifiers. The examples are:

- the missing limit (EX-ONT-002, CASE-04);
- an aggregate without each-occurrence (EX-PC-008);
- a malformed amount;
- an occurrence coverage with a retroactive date;
- a scheduled endorsement that was not supplied, and a complete package;
- a `PerPerson` limit that validates structurally and is documented as F0065 `NOT_APPLICABLE`.

## Step 4 — Compile and Commit (S0006 AC1–AC3)

`python -m brain_ontology.cli compile ontology/releases/insurance-gl/1/release.yaml`, then `--check` in CI. Mutating the foundation module without a new version must fail with `DEPENDENCY_UNRESOLVED`. Assert that the projection mapping covers every new property.

## Step 5 — Runtime Proof on PostgreSQL (S0006 AC4–AC7, S0004)

Install by ServicePrincipal. Cases: idempotent reinstall, injected-failure rollback and a denied install with audit. Generate the impact report against the active `foundation@1`: all foundation term declarations and module digests remain unchanged; added insurance/GL terms and constraints are listed, including the expected `constraint_tightening` on current subject `foundation.party` from the newly declared authoring-only role/party disjoint constraint; unexamined populations remain listed. Do not suppress this truthful compatibility delta. R7 changes the subject orientation to repair a demonstrated parent-replacement escape, with impact retained. The steward reviews the actual report. Then:

- `OntologySteward` review and activation;
- a concurrent activation (`SELECTION_CONFLICT`);
- rollback.

Then prepare the registry, resolve `gl:limit@v1` slots per basis and commit money values. Refusal cases: missing basis or currency, float, negative, unknown basis code (`QUALIFIER_CODE_UNKNOWN` at resolution), and an uninstalled release (`PREDICATE_UNREGISTERED`). At commit, a mismatched basis is rejected by `FactAnswerPolicy` (`BASIS_QUALIFIER_MISMATCH`) with no version written.

Same-basis amounts resolve the same SINGLE slot. Prove the existing authorized temporal successor behavior with preserved versions, one current value at each valid/known coordinate and no overlap; do not interpret "same-basis conflict" as a new blanket refusal of a second valid commit. F0008/F0010 succession semantics remain unchanged and proposal/conflict orchestration stays F0018.

## Step 6 — Delivery Proof (S0007)

Run `semantic_examples` and `semantic_rdf --require` on production IRIs, then Turtle/JSON-LD isomorphism and the subclass/inverse entailments. Re-express EX-GL-001 with the same outcomes. Also deliver the legacy inventory, F0011 conformance, the full engine suite, the KG gates, ≥80% changed-code coverage, and recorded compile/install timings.

## Acceptance Criteria to Implementation / Proof Map

| Story | ACs | Implementation | Proof |
|---|---|---|---|
| S0001 | AC1–AC7 | insurance-core module; disjoint authoring constraint | Module fixtures, §23 mapping test, closure query |
| S0002 | AC1–AC7 | insurance-core relations and constraints | Example snapshots per relation; Cedar Bridge rows |
| S0003 | AC1–AC6 | GL module classes, codes, properties | GL fixtures; basis distinctness; form-wording scan |
| S0004 | AC1–AC7 | Step 1 runtime; GL money predicates | Registry/commit tests on PostgreSQL; unchanged suites; inventory |
| S0005 | AC1–AC6 | Completeness and expected-forms constraints | Example runs with expected outcomes |
| S0006 | AC1–AC7 | Release request; F0012 install/activation path | Double compile; PostgreSQL install/activation/rollback |
| S0007 | AC1–AC6 | Example and RDF re-expression | Gate logs, RDF output, coverage, timings |

## Phase B Reconciliation (story text amended with this plan)

| # | Conflict | Resolution |
|---|---|---|
| R1 | S0003 AC2 gave `hasLimit` a derived inverse, but under ADR-0084 D3 a limit is a qualified money value, not an entity, so it has no inverse | AC2 now names `hasForm`'s inverse as the declared-but-derived one; `hasLimit` is the qualified money predicate |
| R2 | S0006 edge case: install "refused without foundation@1". The composed release carries foundation@1 as a locked member | Edge case amended: installing never installs different foundation content; an existing `foundation@1` module version is reused by digest |
| R3 | S0007 AC3: "program and product names". Products are code values, and names use the `sys` name predicates | AC3 amended: name kinds are declared code values for the name carrier's `name_kind`; product names are code-value labels |
| R4 | Rework run `2026-12-11-55bce0f4`: S0004 AC3 named only missing basis, missing currency and malformed amounts; the mismatched-basis check sat at slot resolution, so `FactAnswerPolicy` would accept it | AC3 amended: a value whose basis differs from its slot's basis qualifier is rejected by answer canonicalization with `BASIS_QUALIFIER_MISMATCH` |
| R5 | Feature-run foundation-reuse proof: the planned Underwriter class preferred label duplicates an existing foundation role-kind code label | Runtime preferred label is `Underwriter role`; the IRI, definition and role class meaning are unchanged; dependent module digests are recomputed |
| R6 | Step 5 and S0006 AC5's shorthand "foundation unchanged" could imply an empty impact result, despite the explicitly required disjoint authoring constraint on `foundation.role` | Verify unchanged foundation term declarations/module digests; require the truthful added authoring-only `constraint_tightening` in the reviewed report. Do not weaken impact classification |
| R7 | A fresh-root probe accepted `insurance.insured` with its only parent replaced by `foundation.party`: the original role-vs-party disjoint constraint caught only dual ancestry | Orient the existing disjoint declaration at `foundation.party` and explicitly name `foundation.role` plus all five known insurance role classes; prove replacement refusal for all five against party/organization without prior GL history. The truthful tightening subject is now `foundation.party` |
| R8 | `SINGLE` does not imply required presence; the inverse policy-to-terms relation lacked explicit cardinality/minimum, and program account/form identifier/edition presence lacked example declarations | Add the five explicit example-validation minimums above, derived inverse cardinality, and contextual positive/missing-link/form-edition proofs; no new canonical admission/runtime identity behavior |
| R9 | ADR-0084's shorthand "same-basis conflict" could be misread as refusing any second valid same-slot commit, contrary to required shipped temporal compatibility | Same-basis values resolve one SINGLE slot and follow F0008/F0010 authorized succession/version rules; prove preserved history/one current value/no overlap, with no new commit block or F0018 conflict producer |

No AC count changes (46). The operator confirmed R1–R3 with Phase B approval and R4 with the rework re-approval (`approve-phase-b`, 2026-12-12). R5–R9 are feature-run implementation reconciliations of already approved foundation reuse, role/required-link/form semantics, truthful impact and temporal compatibility requirements, recorded under `workstate.py decision --topic plan-story-reconcile`; they introduce no new insurance rule or runtime consumer.

## Scope Breakdown and Handoffs

| Layer | Scope |
|---|---|
| Backend / ontology | Steps 1–5 |
| QA | AC-to-test map, PostgreSQL proofs, example gates |
| DevOps | CI `compile --check` for both releases |
| Frontend | Generated F0011 contract snapshots and cross-language conformance; no rendering work |
| AI | Not in scope |
| Security | Review of the two new resolution reasons and the unchanged authorization surface |

Handoffs: F0014 (expected forms), F0015 (profiles on `insurance-gl@1`), F0016 (release reference on runs), F0017/F0018 (`canonical-admission` constraints, policy-number resolution), F0034 (projection), F0065 (complete-limit precondition, `gl:limit@v1` selection).

## Integration Checkpoints and Completion Criteria

1. After Step 1: foundation `--check` unchanged; F0007/F0008/F0012 suites green.
2. After Step 4: committed `insurance-gl/1` reproduces byte for byte.
3. After Step 5: every PostgreSQL proof passes; audit rows present for allowed and denied decisions.
4. Completion: 46/46 ACs with observed proof; ≥80% changed-code coverage.

## Risks and Blockers

- **Digest stability:** normalization must not emit an empty `qualifiers` field, or foundation@1's digest changes (mitigated by the Step 1 `--check`).
- **Code-value lookup:** `QUALIFIER_CODE_UNKNOWN` reads code values of the slot's release in the same unit of work; it must not fall back to the active release (ADR-0081 D6).
- **Contract widening:** G0 classifies the three authored schema changes above and the authored API 422 description. AR-M1 is resolved by source-first generation; never edit a generated bundle or create an answer enum in the slot-resolution result.
- **Answer boundary:** the basis check must run in `FactAnswerPolicy`; a check placed only in slot resolution lets a mismatched basis through on commit (rework finding 1).
- **Example drift:** preserve original illustrative Cedar Bridge source/evidence history. The parallel `planning-mds/examples/commercial-pc-account/insurance-gl/` bundle maps owned cases onto production IRIs and validates the same outcomes; edit its authored inputs and regenerate its outputs, never generated snapshots. Link the source lineage and label synthetic development fixtures explicitly.

## DI Registration / Runtime Deployment

No new service or composition change: the API keeps the per-request `ReleasePredicateRegistry`. Installing and activating `insurance-gl@1` in any tenant/KB is an operator action, not part of deployment.

## Required Role Matrix

| Role | Required | Reason |
|---|---|---|
| Backend Developer | Yes | Runtime qualifier support and module content |
| Quality Engineer | Yes | PostgreSQL and example proofs |
| Code Reviewer | Yes | Contract and runtime changes |
| Security Reviewer | Yes | New resolution reasons on the commit path; no new grant |
| DevOps | Yes | CI release checks |
| Frontend Developer | Yes | Generated contract delivery in experience; no UI change |
| AI Engineer | No | No model calls |
| Architect | Yes | G0 reconciliation and implementation review |

## Planning Status and Follow-ups

Phase B approved 2026-12-12 (`approve-phase-b`). Independent plan-review run `2026-12-11-20ef65d0` is READY; G0 in feature run `2026-12-11-b713d54f` resolves AR-M1 above without changing approved insurance semantics. ADR-0084 stays Proposed until its acceptance proofs are recorded.

## Drift-Reconcile Remediation (feature run `2026-12-13-bc44f6c0`)

**Trigger:** independent feature review `2026-12-13-89b8cdfd` returned CONDITIONALLY DONE: 0 critical, 1 high, 15 medium and 21 low findings. The operator chose a full drift-reconcile rerun of approved run `2026-12-11-b713d54f` (rerun_of) covering all 37 findings. The approved run stays historical: no file in it is edited. G8 of this run supersedes it through `patch-prior-manifest.py`.

**Base and head:** `scm.base_ref` is `85d19c2`, the PR #85 merge on `main`. The remediation source is committed on branch `fix/F0013-review-remediation` before G2. `scm.head_ref` records that commit, so the reviewed source set and the merged source set are identical (FR-CR-02). Any source change after the G3 reviews forces those reviews to run again.

No new story, acceptance criterion, business rule, reason code, route, grant, migration or ontology release byte is introduced. Both shipped releases (`foundation@1`, `insurance-gl@1`) must stay byte-identical.

| ID | Findings | Change | Owner | Proof |
|---|---|---|---|---|
| RM-01 | FR-OPS-01, FR-PM-03 | Done before G0. An annotated tag `evidence/F0013-base` on `9cf9de4` was pushed to origin, making the prior run's baseline reachable on `main`. Main CI run 49119349473 (attempt 2) is green across all 6 jobs. | DevOps | `gh run view 49119349473`; `git ls-remote --tags origin` |
| RM-02 | FR-ARCH-01, FR-CR-04 | Generalise the two GL-only guards. (a) The compiler foundation-reuse guard (S0001 AC3) applies to every non-foundation module, replacing the `{insurance-core, general-liability}` list. (b) The `FactAnswerPolicy` nonnegative and ISO 4217 minor-unit guard applies to every money contract that declares a `basis` qualifier, replacing the GL key list. In the shipped releases exactly `gl:limit`, `gl:deductible` and `gl:retention` match, so behaviour is unchanged. This supersedes the "G0 supplement — GL-only amount constraints" binding. Shared semantics: run blast.py before editing and amend ADR-0084. | Architect + Backend | Unit tests: a non-GL money predicate with a basis qualifier is guarded; a money predicate without a basis qualifier is unchanged; a third module copying a foundation label is refused. Both releases pass `compile --check`. |
| RM-03 | FR-CR-05, FR-ARCH-06, FR-ARCH-02 | ADR-0084 text: D6 lists location as optional context (matching the code and the projection mapping). D3 states that the location `range` is enforced at authoring time, while runtime checks KB-scope only until F0017. Record RM-02 as an amendment. Prepare an ADR-0084 acceptance request for the operator at G4. Acceptance remains an operator decision. | Architect | ADR diff; G4 decision record |
| RM-04 | FR-QE-02, FR-QE-05, FR-QE-06 | Tests. S0006 AC2: change a foundation byte without a new version and expect `DEPENDENCY_UNRESOLVED`. S0001 AC1: range and missing-digest variants on the F0013 modules. S0004 AC3: deny-before-resolve ordering asserted with a resolution spy. S0004 AC5: audit row tied to the commit. S0006 AC6: activation audit rows asserted. Split the aggregated `check_rdf` proof into per-AC assertions, and cite node IDs for S0001 AC4. | QE + Backend | Engine and PostgreSQL suites in the runtime containers |
| RM-05 | FR-CR-07, FR-CR-03 | Teaching-validator robustness: explicit errors instead of KeyError, a single `normalized.json` read, and no circular re-import. Wrap the three lines over 120 characters in `build_insurance_gl_examples.py`. The example output bytes must not change. | Backend | `scripts/validation/tests`; example `--check` byte identity |
| RM-06 | FR-CR-06, FR-SEC-04, FR-OPS-06 | CI. Add `BRAIN_REQUIRE_POSTGRES=1` so that an unreachable PostgreSQL fails, rather than skips, integration tests in `runtime-stack`; the local skip convention is kept. Add a top-level `permissions: contents: read`, pin every action to a commit SHA, and set `persist-credentials: false` on checkouts that do not push. Restore the host Python 3.13 foundation and insurance-gl `compile --check` in `runtime-suites`. | DevOps | Workflow YAML check; branch CI run |
| RM-07 | FR-SEC-03, FR-OPS-04 | Hash-locked constraints for the `semantic-validation` stage (rdflib, pyshacl, owlrl and their transitive dependencies), installed with `--require-hashes`. | DevOps | Image build; `check_pins.py`; RDF proof in the rebuilt image |
| RM-08 | FR-OPS-05 | The installed-wheel probe calls `iso4217_minor_units()` from site-packages. | DevOps + Backend | `installed_probe.py` in the contracts job |
| RM-09 | FR-ARCH-04, FR-ARCH-05 | KG. Bind the ISO minor-units JSON, the `brain-domain/pyproject.toml` package-data change and the generated schema copies. Correct the F0013 feature note and the adr:0084 node note. Add a superseded-by header to the archived module design YAMLs, citing as-built pins and reconciliations R5/R7/R8. Edit `kg-source/**` only, then run `compile.py`. | Architect | `validate.py --check-symbols --check-drift --check-decisions`; G7 reconciliation |
| RM-10 | FR-PM-04, FR-PM-05, FR-PM-07, FR-PM-08 | Trackers at the G8 archive-move checkpoint: close the AC checklist from the proof map, mark BLUEPRINT stories Done and remove F0013 from "remaining", record the SEC-01 resolution in STATUS, ROADMAP and BLUEPRINT, and update GETTING-STARTED. | Product Manager | `validate-trackers.py`; story-index currency |
| RM-11 | FR-PM-01, FR-PM-02, FR-PM-06, FR-PM-09, FR-CR-01, FR-CR-02, FR-SEC-01, FR-SEC-02, FR-SEC-05, FR-OPS-02, FR-OPS-03, FR-QE-03, FR-QE-04, FR-QE-07, FR-ARCH-03 | Fresh evidence in this run over the committed head. Full code, security and deployability reviews, including the PR #85 delta. `security_sensitive_scope: true` because of the dependency and container exposure. All four scan classes rerun. The SEC-01 raw severities (1 critical, 3 high) are reclassified honestly and resolved with the 0-advisory re-audit. A durable full-suite JUnit result for the final tree is kept in the repo. The fixture change is disclosed. A traceability statement covers the bundled PR #85 content. The prior run is superseded at G8, never edited. | All roles | G2–G8 validators |
| RM-12 | FR-CR-03 (framework) | In nebula-agents, make `check-code-quality.py` accept file paths and fail on an empty scan set. This is outside FEATURE_ID, so it is a separate framework branch, and the product pin does not change in this run. | Framework | Framework tests |

**Knowledge-graph delta:** no new canonical node. RM-02 and RM-06 to RM-09 touch existing bound source; RM-09 adds bindings for the unbound surfaces listed above. G7 reconciles against the G0 pre-build receipt of this run.

## Knowledge-Graph Binding Plan

This is the pre-build prediction for feature run `2026-12-11-b713d54f`; G7 reconciles it against the as-built diff. The Architect owns all authored semantic nodes/bindings and uses `compile.py` for projections. No generated `knowledge-graph/*.yaml` is edited by hand. Existing nodes are reused; no additional canonical concept is predicted beyond activating the planned `capability:insurance-gl-ontology-release` on observed runtime proof.

| Existing node / capability | Intended source surfaces | Binding action at G7 |
|---|---|---|
| `capability:insurance-gl-ontology-release` | `ontology/modules/insurance-core/**`, `ontology/modules/general-liability/**`, `ontology/releases/insurance-gl/**`, `engine/packages/brain-ontology/tests/test_f0013_*.py`, `engine/tests/integration/test_f0013_*.py` | New `planning-mds/kg-source/bindings/f0013.yaml` cohesive globs; update the existing capability node from planning-only to observed evidence |
| `capability:foundation-ontology-release` | `engine/packages/brain-ontology/src/brain_ontology/authoring.py`, `compiler.py`; `engine/packages/brain-persistence/src/brain_persistence/ontology_releases.py` | Confirm existing `f0012.yaml` bindings; extend only for newly uncovered source/test surfaces |
| `capability:release-backed-predicate-registry`, `capability:factslot-identity-resolution` | `engine/packages/brain-factslots/src/brain_factslots/predicates.py`, `resolution.py`, `ports.py`; `engine/packages/brain-domain/src/brain_domain/fact_slots.py`; `engine/packages/brain-persistence/src/brain_persistence/fact_slots.py` | Confirm existing F0007/F0012 bindings and bind new tests |
| `capability:typed-fact-answer` | `engine/packages/brain-factslots/src/brain_factslots/answers.py`, `engine/packages/brain-domain/src/brain_domain/fact_answers.py` | Confirm existing binding and add F0013 negative/positive proof tests |
| `capability:offline-contract-bundle` and existing schema nodes | `planning-mds/schemas/ontology-module-authoring-v1.schema.json`, `ontology-release-manifest-v1.schema.json`, `fact-slot-resolution-result-v1.schema.json`; `planning-mds/api/brain-api.yaml`; `scripts/contracts/sources.yaml`, conformance case inventories; generated `schemas/contracts/v1/**` and package `resources/v1/**`, `generated/contracts_v1.py` | Reuse existing schema nodes and source-generation globs; affirm generated layers are projections, not new authority |
| `capability:semantic-example-validation` | `scripts/validation/validate_semantic_examples.py`, `validate_semantic_rdf.py`, `build_commercial_pc_snapshot.py`; continuing commercial-P&C/GL fixtures and generated snapshots | Confirm existing example bindings, add any new scoped GL validation helper or fixture surface |
| Existing runtime/toolchain and ontology capability bindings | `.github/workflows/ci-gates.yml` or existing lifecycle command configuration if required for both release checks | DevOps owns CI wiring; Architect binds the actual changed path at G7; no new deployable is predicted |

G0 captures the graph through `reconcile.py --capture-prebuild` before implementation. G7 uses that receipt and the explicit base/head diff, reports planning recall/missed paths, and resolves every touched source path through current bindings or approved exemptions. Logical `F0013/` document references remain stable across PM archive closeout; source globs above are code/runtime paths that do not move.
