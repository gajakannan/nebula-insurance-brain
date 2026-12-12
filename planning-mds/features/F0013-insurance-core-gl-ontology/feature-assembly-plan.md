# Feature Assembly Plan — F0013: Insurance Core GL ontology

**Created:** 2026-12-12
**Author:** Claude / Architect
**Status:** Phase B approved 2026-12-12 by operator token `approve-phase-b` (R1–R3 confirmed); re-approved 2026-12-12 in Phase B rework run `2026-12-11-55bce0f4` by operator token `approve-phase-b` (R4, answer-boundary basis check)
**Plan Run:** 2026-12-11-f7db6927 (A+B, new)
**Requirements:** Phase A approved 2026-12-12 (operator reply `approve phase a`); seven stories, 46 ACs; G1 decisions D1–D4; assumptions A1–A10.
**Governing design:** [ADR-0084](../../architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md) (Proposed), on the as-built [ADR-0081](../../architecture/decisions/ADR-0081-foundation-ontology-authoring-and-release-runtime.md) runtime.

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
| `engine/packages/brain-contracts/src/brain_contracts/resources/v1/brain-api.openapi.json` (+ generated `contracts_v1.py`) | Add `BASIS_QUALIFIER_MISMATCH` to the fact-answer rejection reasons (answer canonicalization) |
| `engine/packages/brain-ontology/src/brain_ontology/authoring.py` | Validate qualifiers: names unique, `code_of` resolves to a class, `range` resolves for `entity_ref` |
| `engine/packages/brain-ontology/src/brain_ontology/compiler.py` | Normalize qualifiers only when present (foundation digest unchanged); emit them in manifest predicate entries |
| `engine/packages/brain-factslots/src/brain_factslots/predicates.py` | `contract_from_row` builds `QualifierSpec`s from the row's normalized qualifiers |
| `engine/packages/brain-persistence/src/brain_persistence/ontology_releases.py` | `predicates()` selects `normalized->'qualifiers'` and the release's code values per `code_of` class |
| `engine/packages/brain-factslots/src/brain_factslots/resolution.py`, `engine/packages/brain-domain/src/brain_domain/fact_slots.py` | `SlotReason.QUALIFIER_CODE_UNKNOWN` check before any slot is created |
| `engine/packages/brain-factslots/src/brain_factslots/ports.py`, `engine/packages/brain-persistence/src/brain_persistence/fact_slots.py` | `StoredSlot.qualifiers`; `slot()` loads the slot's `fact_slot_qualifier` rows |
| `engine/packages/brain-factslots/src/brain_factslots/answers.py`, `engine/packages/brain-domain/src/brain_domain/fact_answers.py` | `FactAnswerPolicy.canonical_value` rejects a money value whose `basis` differs from the slot's `basis` qualifier with `AnswerReason.BASIS_QUALIFIER_MISMATCH`, after `BASIS_REQUIRED` and before any write |
| `scripts/contracts/sources.yaml` | Updated source hashes for the three widened schemas |
| `scripts/validation/validate_semantic_examples.py`, `validate_semantic_rdf.py`, `build_commercial_pc_snapshot.py` | Re-express GL-owned Cedar Bridge rows and the GL interchange fixtures on production IRIs |
| `planning-mds/examples/commercial-pc-account/records.json`, `planning-mds/examples/README.md` | Production IRIs for GL-owned rows; concept/example index entries |

## New Files

| Path | Purpose |
|---|---|
| `ontology/modules/insurance-core/module.yaml`, `changes.yaml` | From the design file; no change records in version 1 |
| `ontology/modules/general-liability/module.yaml`, `changes.yaml` | From the design file plus D3 qualifiers |
| `ontology/releases/insurance-gl/1/release.yaml` + five compiled outputs | Composed release request and committed outputs |
| `engine/packages/brain-ontology/tests/test_f0013_*.py`, `engine/tests/integration/test_f0013_*.py` | Unit and PostgreSQL proofs |
| `planning-mds/features/F0013-insurance-core-gl-ontology/legacy-slot-type-inventory.md` | S0004 AC7 |
| Example fixtures under `planning-mds/examples/commercial-pc-account/boundaries/` | Incomplete-package and occurrence-with-retro-date boundaries |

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

## Step 2 — Insurance-Core Content (S0001, S0002)

Copy the design file. Add a §23 mapping table to the module header or test (S0001 AC2). Negative fixtures cover a range dependency, a duplicated foundation term, a role class under `foundation.party` (refused by the `authoring` disjoint constraint) and a missing `temporal_kind`. Example snapshots cover EX-PC-002/003/005/016/019/020 rows on production IRIs.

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

Install by ServicePrincipal. Cases: idempotent reinstall, injected-failure rollback and a denied install with audit. Generate the impact report against the active `foundation@1` (added terms only, foundation unchanged, unexamined populations listed). Then:

- `OntologySteward` review and activation;
- a concurrent activation (`SELECTION_CONFLICT`);
- rollback.

Then prepare the registry, resolve `gl:limit@v1` slots per basis and commit money values. Refusal cases: missing basis or currency, float, negative, unknown basis code (`QUALIFIER_CODE_UNKNOWN` at resolution), and an uninstalled release (`PREDICATE_UNREGISTERED`). At commit, a mismatched basis is rejected by `FactAnswerPolicy` (`BASIS_QUALIFIER_MISMATCH`) with no version written.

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

No AC count changes (46). The operator confirmed R1–R3 with Phase B approval and R4 with the rework re-approval (`approve-phase-b`, 2026-12-12).

## Scope Breakdown and Handoffs

| Layer | Scope |
|---|---|
| Backend / ontology | Steps 1–5 |
| QA | AC-to-test map, PostgreSQL proofs, example gates |
| DevOps | CI `compile --check` for both releases |
| Frontend / AI | Not in scope |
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
- **Contract widening:** three schema changes and the fact-answer rejection-reason list in the OpenAPI contract need ADR-0079 compatibility classification at G0.
- **Answer boundary:** the basis check must run in `FactAnswerPolicy`; a check placed only in slot resolution lets a mismatched basis through on commit (rework finding 1).
- **Example drift:** the Cedar Bridge snapshots are generated; edit `records.json` and refresh digests (commercial P&C handoff).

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
| Frontend Developer | No | No UI |
| AI Engineer | No | No model calls |
| Architect | Yes | G0 reconciliation and implementation review |

## Planning Status and Follow-ups

Phase B approved 2026-12-12 (`approve-phase-b`). A separate plan-review precedes the feature action. ADR-0084 stays Proposed until its acceptance proofs are recorded.
