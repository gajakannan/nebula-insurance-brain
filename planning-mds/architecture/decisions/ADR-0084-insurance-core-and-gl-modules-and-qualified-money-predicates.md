# ADR-0084: Insurance-Core and GL Modules and Qualified Money Predicates

## Status

- [ ] Proposed
- [x] Accepted
- [ ] Superseded
- [ ] Rejected

**Date:** 2026-12-12; **Accepted:** 2026-12-14 by operator decision at G4 of feature run `2026-12-13-bc44f6c0` (`Accept ADR-0084`). The acceptance conditions below are recorded in runs `2026-12-11-b713d54f` and `2026-12-13-bc44f6c0`. The decision includes the D3 amendment: every basis-qualified money value is nonnegative and bounded by ISO 4217 minor units (CR-R6).
**Deciders:** Architect (F0013 plan run `2026-12-11-f7db6927`); operator decisions D1–D4 at G1 and Phase A approval `approve phase a` (2026-12-12)
**Builds on:** [ADR-0081](ADR-0081-foundation-ontology-authoring-and-release-runtime.md) (Proposed; authoring, release and registry runtime, as built by F0012), [ADR-0039](ADR-0039-typed-insurance-values-and-completeness.md) (Proposed; qualified money, scoped identifiers, completeness), [ADR-0070](ADR-0070-account-party-and-role-model.md) (Proposed; account, party and role), [ADR-0077](ADR-0077-factslot-identity-and-typed-answer-carriers.md) D2/D3 (Accepted; predicate keys, qualifiers), [ADR-0064](ADR-0064-time-interpretation-and-valid-time-precision.md) and [ADR-0066](ADR-0066-names-are-time-bounded-claims.md) (Proposed).
**Plan approval:** Phase B approved 2026-12-12 by operator token `approve-phase-b` (approves the plan, not formal ADR acceptance); D3 boundary rework re-approved 2026-12-12 in run `2026-12-11-55bce0f4`.
**Amended:** 2026-12-13 in drift-reconcile feature run `2026-12-13-bc44f6c0` after feature review `2026-12-13-89b8cdfd`. D3 amount guard generalised (FR-ARCH-01), D3 location range scope stated (FR-ARCH-06), D6 context corrected (FR-CR-05). Behaviour for both shipped releases is unchanged.
**Feature:** [F0013](../../features/archive/F0013-insurance-core-gl-ontology/README.md); [assembly plan](../../features/archive/F0013-insurance-core-gl-ontology/feature-assembly-plan.md).

## Context

F0012 shipped `foundation@1` and the authoring/compile/install/activation runtime. F0013 must add the master blueprint §23 insurance-core classes (operator D2), the §24 GL vocabulary with both triggers and all ten limit bases (D3), schedule-driven expected forms (D4), and GL money predicates that a commit cannot store without currency and basis (D1).

Two as-built facts shape the design:

1. A money value carries its basis as a free code inside the value (`fact_values.canonical_money`). Nothing ties the basis to a slot, so two limits with different bases on one coverage would collide in one SINGLE slot.
2. Release-backed predicate contracts carry no qualifiers: the compiler emits `qualifiers: []` and `contract_from_row` builds none. The ADR-0077 D3 qualifier machinery (`QualifierSpec`, `canonical_qualifiers`, `QUALIFIER_*` reasons) exists for static contracts only.

## Decision

### D1. Modules and composed release

- `ontology/modules/insurance-core/module.yaml` (`insurance-core@1`, predicate namespace `ins`) depends on `foundation@1#sha256:5a057c7a…f48f020`. `ontology/modules/general-liability/module.yaml` (`general-liability@1`, namespace `gl`) depends on foundation and insurance-core at exact digests.
- Term IDs: insurance-core terms use `insurance.<class>` and `insurance.<class>.<property>`; GL coverage terms use `insurance.gl.*`; code values use their class prefix (`insurance.limit-basis.each-occurrence`, `insurance.coverage-trigger.claims-made`). The longest code value ID is 61 characters, inside the 64-character code grammar of money bases and qualifiers.
- Composed release `insurance-gl`, sequence 1, members foundation@1 + insurance-core@1 + general-liability@1, `predecessor: ../../foundation/1`, committed under `ontology/releases/insurance-gl/1/`. Foundation is a locked member at its committed digest; installing the composed release never installs different foundation content, and an existing `foundation@1` module version is reused by digest.
- The plan-time trial compile of the [design files](../../features/archive/F0013-insurance-core-gl-ontology/insurance-core-module-design.yaml) passed and was byte-identical on `--check`: 89 new terms, 40 predicates (15 `fnd`, 21 `ins`, 4 `gl`), 13 constraints, every new property projected or omitted. The plan-time trial release reference is `ontrel:sha256-3dcc8b3a…4eb6`. It is not committed, and it changes when D3 adds qualifiers.

### D2. Vocabulary boundaries

- Every §23 class is declared once. `Account` reuses `foundation.account`. `Location` specializes `foundation.place`.
- Insured, Broker, Carrier, MGA and Underwriter are subclasses of `foundation.role`, which sits under `foundation.thing`, not `foundation.party`. One `disjoint` constraint (stage `authoring`) targets `foundation.party` and names `foundation.role` plus all five known insurance role-class IDs. This preserves general role/party disjointness and refuses a known role class under party/organization even when its role parent is replaced, rather than merely adding dual ancestry. Production positive ancestry remains tested. Two role kinds are added as `foundation.role-kind` code values: `issuing-carrier` and `managing-general-agent` (`PartyRoleTypeCode` unmapped).
- Quote, Binder, Renewal, Claim, Loss, Premium, Rate, Exposure, Risk and UnderwritingDecision are classes only, and their definitions name the owning future module.
- A product is a code class (`businessowners`, `monoline-general-liability`) carried by `ins:termProduct@v1`. Composition is the set of a term's coverages (`ins:coveragePolicyTerm@v1`); no rule infers a coverage from a product.
- Forms are `insurance.coverage-form` entities with a scoped `ins:formIdentifier@v1` (issuer scheme, form-number type, number) and a verbatim `ins:formEdition@v1`. No form wording is stored.
- Names: `insurance.name` (no predicate) documents that names are served by the four `sys` name predicates. `insurance.name-kind` code values (`legal`, `trade`, `former`, `abbreviation`, `informal`) are the values of the name carrier's existing `name_kind` field. Product names are code-value labels, not name facts.
- Feature proof disambiguates the new `insurance.underwriter` class preferred label to `Underwriter role` because `foundation.role-kind.underwriter` already uses `Underwriter`. Its IRI, definition and parent are unchanged; labels do not establish identity.

### D3. Qualified money predicates

- **Authoring:** `ontology-module-authoring/v1` gains an optional `qualifiers` array on predicate-bearing properties: `{name, value_type: code|entity_ref, required, code_of | range}`. This is an additive widening. Normalization omits an absent `qualifiers` field, so the foundation module and release digests are unchanged, and `compile --check` of `ontology/releases/foundation/1` stays green.
- **Manifest and registry:** compiled predicate entries carry the declared qualifiers (the manifest schema already allows a `qualifiers` array; its items gain a closed shape). `contract_from_row` builds `QualifierSpec`s from `ontology_term.normalized`, so no DDL change is needed.
- **GL predicates:** `gl:limit@v1`, `gl:deductible@v1` and `gl:retention@v1` are SINGLE, `money`, `STATE`, with subject `insurance.gl.coverage`. Each declares the qualifiers `basis` (required, `code_of: insurance.limit-basis`) and `location` (optional, `entity_ref` to `insurance.location`). The `range: insurance.location` declaration is enforced when the module is authored and compiled. At runtime, slot resolution and `canonical_qualifiers` check only that the `entity_ref` names an entity in the slot's knowledge base, not its class, matching how relationship objects are handled until entities gain ontology typing in F0017. Slot identity is therefore (coverage, predicate, basis[, location]). Two each-occurrence amounts compete within the same SINGLE slot; an authorized later commit follows the shipped F0008/F0010 temporal succession rules, preserving history and one current value at each valid/known coordinate. F0013 adds no blanket refusal of a second valid commit. An each-occurrence limit never shares a slot with an aggregate; proposal/conflict orchestration stays F0018.
- **Slot resolution (`SlotReason`):** a `code` qualifier value must be a `code_value` of its `code_of` class in the slot's predicate release, or resolution is rejected with `QUALIFIER_CODE_UNKNOWN` before any slot is created. `fact-slot-resolution-result-v1` widens its reason enumeration by this value.
- **Answer canonicalization (`AnswerReason`, rework run `2026-12-11-55bce0f4`):** committed values are validated by `FactAnswerPolicy.canonical_value`, not by slot resolution, so the basis check belongs there. `FactSlotStore.slot()` loads the slot's authoritative `fact_slot_qualifier` rows into `StoredSlot.qualifiers`. When the slot's contract declares a `basis` qualifier, a present money value whose `basis` differs from the slot's stored `basis` qualifier is rejected with `FactAnswerRejected(BASIS_QUALIFIER_MISMATCH)` before any version is written. It is ordered after `BASIS_REQUIRED` in the value-detail precedence. Slots without a declared `basis` qualifier (every `sys`/`fnd` predicate) skip the check. `AnswerReason` gains the value. The existing API exception mapping emits lowercase `basis_qualifier_mismatch` through the unchanged 422 `ProblemDetails.code` string, without detail. Document the reason in the authored `planning-mds/api/brain-api.yaml` commit-response description and regenerate OpenAPI. No answer-rejection enum exists in `fact-answer-v1`, and no generated file or slot-resolution enum is edited for this answer-only reason (feature G0 clarification AR-M1, run `2026-12-11-b713d54f`).
- Existing `BASIS_REQUIRED`, `CURRENCY_INVALID` and `MONEY_FLOAT_REJECTED` remain unchanged. No rule restricts a basis by coverage (PRD A4).
- **Approved negative/scale requirements (feature G0 supplement, run `2026-12-11-b713d54f`; generalised by the 2026-12-13 amendment):** S0004 AC3 and its amount-scale edge require nonnegative GL money and refusal of excess currency precision, but shipped generic money deliberately permits negatives and arbitrary decimal precision. Apply the extra check to every money contract that declares a `basis` qualifier, whatever its namespace. A basis-qualified amount is a coverage amount (limit, deductible, retention). In `insurance-gl@1` exactly `gl:limit@v1`, `gl:deductible@v1` and `gl:retention@v1` qualify, so the shipped behaviour is unchanged, and a later line-of-business module's coverage amounts are guarded with no engine change. Money without a declared `basis` qualifier keeps the generic semantics. In `FactAnswerPolicy.canonical_value`, after `parse_answer` has preserved the existing conversion/amount/currency/basis precedence and before basis-equality validation, reject a negative exact amount or one not expressible in the currency's declared minor unit with the existing `DECIMAL_INVALID` reason (public `decimal_invalid`). Never round, convert, or change generic, static, foundation or legacy money semantics. Compare the canonical exact value, so insignificant trailing zeros do not constitute rounding. Minor units come from a checked-in, source-digested snapshot of the official ISO 4217 maintenance agency SIX List One `CcyMnrUnts`; numeric declarations are integer scales and `N.A.` is `null` (no declared decimal-scale bound, never an invented two digits). The existing pinned alphabetic currency allowlist remains unchanged. Runtime reads only the installed local snapshot; no network lookup participates in commit.
- Contract-version handling for both widenings follows ADR-0079 and is confirmed at feature G0.

### D4. Constraints and consumers

| Constraint | Construct / stage | Consumer | Effect |
|---|---|---|---|
| `insurance.gl.constraint.complete-limit` | minCardinality / `assessment-preconditions` | F0065 | Missing input → `UNKNOWN` |
| `insurance.gl.constraint.expected-forms` | custom / `consumer-defined` | F0014 | Missing component → package `INCOMPLETE` |
| `insurance.gl.constraint.supplied-limit-well-formed`, `one-trigger`, `retro-date-claims-made-only` | `example-validation` | semantic-examples gate | Fail the example |
| `insurance.constraint.one-policy-per-term`, `one-account-per-policy`, `one-program-per-policy` | maxCardinality / `canonical-admission` | F0017/F0018 | Declared; not executed here |
| `insurance.constraint.policy-has-account`, `policy-number-scoped`, `endorsement-complete`, `endorsement-amends-term` | `example-validation` | semantic-examples gate | Fail the example |
| `insurance.constraint.role-classes-not-party-types` | disjoint / `authoring` | compiler | Refuse the release |
| `insurance.constraint.policy-has-term`, `term-has-policy`, `program-has-account`, `form-has-identifier`, `form-has-edition` | minCardinality / `example-validation` | semantic-examples gate | Required teaching-snapshot links/form parts; fail only the contextual example |

No constraint makes an absent limit a `canonical-admission` failure. F0013 executes only the `authoring` and `example-validation` constraints.

The composed release retains foundation@1's exact module digest and unchanged term declarations. Its new authoring-only disjoint constraint constitutes a truthful `constraint_tightening` on its current subject `foundation.party` in the existing impact analyzer. The subject orientation changed to fix the demonstrated role-parent replacement escape, not to hide compatibility impact. The steward reviews that added constraint alongside added terms/constraints and unexamined populations; unchanged foundation declarations do not mean an empty compatibility delta (feature-run reconciliations R6/R7).

`SINGLE` means at most one, not at least one. Policy-to-terms is a derived inverse with declared `RELATIONSHIP` cardinality and no stored predicate. A minimum of one term uses the inferred `nebula-tbox-subset/v1` data basis; term-to-policy and program-to-account minimums use asserted facts. Coverage-form identifier and edition are separate required example properties, and different issuer/number/edition tuples remain distinct teaching identities. These five explicit minimum declarations execute only in contextual `example-validation`; existing canonical-admission maximums and later F0017/F0018 admission/resolution ownership remain unchanged. No runtime identity producer or additional canonical commit enforcement is introduced (R8).

### D5. Time and policy periods

Term and endorsement dates are `ETERNAL` dates. `ins:termPeriodConvention@v1` cites `standard-time-at-insured-address` (12:01 a.m. standard time at the named insured's address) or `as-stated`. Relations that can change (account, program, trigger, limits) are `STATE`. No time mention is resolved (scope guard P-2). Datatype ranges follow the authoring v1 `xsd:*` rule; structured carriers (money, identifier) export as `xsd:string` with their `value_type` governing the shape.

### D6. Projection

`HAS_FORM`, `HAS_TRIGGER` and `HAS_LIMIT` (plus `HAS_DEDUCTIBLE`, `HAS_RETENTION`) are mapped edges. The money edges point to value vertices that F0034 synthesizes per slot. The required context is the basis qualifier and the currency; the location qualifier is optional context, present only on location-scoped slots (as compiled in `projection-mapping.json`, corrected 2026-12-13). Derived inverses (`insurance.policy.term`, `insurance.coverage-form.coverage`) and `insurance.name` are omitted with reasons. F0013 writes no projection.

### D7. Authorization and legacy slots

No new role, resource type or grant: install, review, activation and rollback use ADR-0081 D5 (`ontology_release`, `OntologySteward`). Legacy slot types map as follows, with no backfill:

- `each_occurrence_limit` → `gl:limit@v1 {basis: insurance.limit-basis.each-occurrence}`
- `general_aggregate_limit` → `gl:limit@v1 {basis: insurance.limit-basis.general-aggregate}`
- `limit` → unmapped (basis undetermined)

## Consequences

- Amendment 2026-12-13 (run `2026-12-13-bc44f6c0`): the compiler's S0001 AC3 foundation-reuse guard (duplicate preferred label or definition) applies to every module composed on `foundation`, not only to `insurance-core` and `general-liability`. Together with the D3 generalisation, no engine code names an F0013 module or GL predicate, so a new line-of-business module (blueprint §21; ADR-0011 composable modules) inherits both guards.

- The rework (run `2026-12-11-55bce0f4`) corrected D3's enforcement boundary after a plan audit found that the as-built `FactAnswerPolicy` accepts an aggregate-basis value for an each-occurrence slot.

- F0014 executes the expected-forms rule; F0015 compiles profiles against `insurance-gl@1`; F0016 records its release reference; F0017 resolves `ins:policyNumber@v1` identifiers and executes the cardinality constraints with F0018; F0065 selects `gl:limit@v1` by coverage and basis; F0034 consumes the mapping.
- One additive authoring-schema field, one manifest item shape, one slot-resolution reason and one answer-canonicalization reason need F0011 conformance and review. The answer reason is documented at the authored API response, and all generated resources are regenerated from source; the existing `ProblemDetails` shape stays unchanged. The F0012 suites must stay green.
- ADR-0039, ADR-0045, ADR-0070 and ADR-0081 remain Proposed; F0013 supplies GL money, completeness and role-model evidence.

## Alternatives Considered

| Alternative | Why not |
|---|---|
| One predicate per basis (`gl:eachOccurrenceLimit@v1`, …) | Ten limit predicates plus deductible/retention variants. The basis inside the money value would still be unchecked, and location-scoped limits would need yet more predicates. |
| Limit as an entity with `amount`/`basis` properties (interchange example) | Moves limit conflicts out of slot identity into entity resolution (F0017), and F0065 would need a join to find "the" each-occurrence limit. |
| MULTI `gl:limit@v1` keyed by value | Two different each-occurrence amounts would become two members instead of a conflict. |
| Restrict bases by coverage at admission | Invents a business rule; F0065 reports a basis mismatch as `NOT_APPLICABLE` (PRD A4). |
| Store qualifiers in a new `ontology_term` column | `normalized` already holds the term; no migration is needed. |

## Acceptance (separate from Phase B approval)

Accept when the F0013 feature run records:

- byte-identical compiles of `insurance-gl/1` and an unchanged `foundation/1` `--check`;
- refusals for missing basis or currency and `QUALIFIER_CODE_UNKNOWN` on PostgreSQL, and a commit of an aggregate-basis value to an each-occurrence slot rejected by `FactAnswerPolicy` with `BASIS_QUALIFIER_MISMATCH` and no version written;
- separate slots per basis, and competing same-basis values resolve one SINGLE slot with preserved versions, one current value per valid/known coordinate and no temporal overlap; shipped authorized successor commits remain valid;
- the compiler refusing a release that puts a role class under `foundation.party`;
- the missing-limit, missing-occurrence and incomplete-package example outcomes;
- the GL-owned Cedar Bridge cases on production IRIs.

## References

- [Master blueprint](../master-blueprint.md) §§21, 23, 24, 82, 107
- [F0013 PRD](../../features/archive/F0013-insurance-core-gl-ontology/PRD.md), [assembly plan](../../features/archive/F0013-insurance-core-gl-ontology/feature-assembly-plan.md)
- [F0065 assessment contract](../../features/F0065-grounded-gl-guideline-assessment/assessment-contract.md); [F0012 legacy inventory](../../features/archive/F0012-foundation-ontology/legacy-slot-type-inventory.md)
