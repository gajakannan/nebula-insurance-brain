# F0013 — Insurance Core GL ontology

**Feature ID:** F0013
**Feature Name:** Insurance Core GL ontology
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Phase A approved 2026-12-12 by operator reply `approve phase a`; Phase B approved 2026-12-12 by operator token `approve-phase-b` (plan run `2026-12-11-f7db6927`) and re-approved in rework run `2026-12-11-55bce0f4`
**Plan Run:** `2026-12-11-f7db6927` (A+B, new)

## Feature Statement

**As a** domain steward and document intelligence engineer
**I want** versioned insurance-core and General Liability ontology modules, pinned to the shipped foundation release, with registered GL predicates for qualified limits, deductibles and retentions
**So that** extraction profiles, interpretation runs and the GL guideline assessment can rely on exact, reviewed insurance meaning, and a missing or malformed limit is reported precisely instead of being guessed.

## Business Objective

- **Goal:** deliver the insurance-core and GL modules (master blueprint §§21, 23, 24, 82, 107) on the F0012 authoring and release runtime ([ADR-0081](../../../architecture/decisions/ADR-0081-foundation-ontology-authoring-and-release-runtime.md)), so that F0014, F0015, F0017, F0024 and F0065 can pin one composed GL release.
- **Baseline:** `foundation@1` is the only authored module and release (`ontology/modules/foundation/`). No insurance class, GL predicate or limit basis exists in production vocabulary. The legacy pilot slot types `limit`, `each_occurrence_limit` and `general_aggregate_limit` have no predicate contract ([F0012 legacy inventory](../F0012-foundation-ontology/legacy-slot-type-inventory.md)). Every non-`fnd`, non-`sys` key is `PREDICATE_UNREGISTERED`. The GL interchange and Cedar Bridge examples use an illustrative namespace.
- **Target:** all 46 ACs across seven stories have observed evidence in the later feature run. Zero GL money predicates accepted without currency and basis; zero floating foundation dependencies; zero universal commit failures caused by a missing limit; the GL-owned Cedar Bridge and ontology-release cases pass on production IRIs.

## Problem Statement

F0015 cannot compile a GL extraction profile, F0017 cannot scope policy numbers and F0065 cannot state which coverage, basis and currency a guideline compares, because no production vocabulary names them. The master blueprint lists the insurance-core classes (§23) and GL semantics (§24) only as sketches; §82 shows a `min_cardinality` constraint that, read literally, would reject every commit without an extracted limit. ADR-0039 requires qualified money and scoped identifiers, and ADR-0064/ADR-0066 require temporal kinds, policy-period conventions and name kinds, but no module declares them.

## Scope & Boundaries

**In Scope (MVP):**

1. An `insurance-core` module declaring every master blueprint §23 class (operator decision D2). Account reuses `foundation.account`; Insured, Broker, Carrier, MGA and Underwriter are role classes played through foundation role assignments, never party subclasses (ADR-0070). Classes outside the GL slice carry definitions, parents, examples and regression references but no FactSlot predicates.
2. Insurance-core relations needed by the GL slice: policy to policy term, policy term to account (exactly one), submission and program links, product-to-coverage composition, endorsement amendment with operation codes, and policy-number and form identifiers scoped by issuer.
3. A `general-liability` module: GL coverage, coverage forms identified by issuer, form number and edition, `Occurrence` and `ClaimsMade` triggers with a retroactive date, and all ten §24 limit basis values (operator decision D3).
4. Registered GL predicates for limits, deductibles and retentions as qualified money (exact decimal, ISO 4217 currency, required basis), with declared cardinality, qualifiers and `temporal_kind`, served by the release-backed registry.
5. Declared constraints with full execution context: a complete-limit precondition for the F0065 assessment consumer, and a schedule-driven expected-forms completeness rule for the F0014 package consumer (operator decision D4). Neither is a canonical-commit gate.
6. Policy-period time-of-day and time-zone convention vocabulary, `temporal_kind` on every property and the name properties and name kinds F0013 owns (ADR-0064, ADR-0066), within the v0.1 scope guard P-2.
7. A composed release pinning `foundation@1` by digest, with a projection mapping for `hasLimit`, `hasForm` and `hasTrigger`, compiled, installed, impact-reported and activated through the F0012 path; and reproducible proof on PostgreSQL and the RDF interchange (operator decision D1).

**Out of Scope / Future owners:**

- F0014: executing the expected-forms rule and recording expected-versus-received components. F0015: profile and TEMPLATE compilation and its manifest artifacts. F0016: interpretation runs and time-mention resolution. F0017: resolving scoped policy numbers and identities. F0018: canonical admission enforcement.
- F0065: guideline rules and the assessment outcome (`UNKNOWN`, `NOT_APPLICABLE`, …). F0013 declares only the preconditions the consumer names.
- Claims, loss, premium, rating, exposure and underwriting-decision semantics beyond class declarations (§21 claims and underwriting modules); financial components of §107.3.
- Property, auto, umbrella, workers' compensation and inland-marine coverage modules; layered limits, attachment points, shared aggregates and extended reporting periods (§107.2 reserves them).
- Form wording or any copyrighted form text; only form identifiers are stored.
- F0030 workbench and extended reasoning, F0034 AGE projection writer, F0066 OPEN extraction (ontology-free). Any HTTP ontology API, screen, reparse, model call or production rollout.

## Personas

See [personas.md](personas.md). Sameer (Domain Steward) owns what an insurance term means and approves the release; Mateo (Document Intelligence Engineer) consumes GL predicates and the pinned release; Priya (GL Underwriter) needs limits whose basis and currency are never ambiguous; Ingrid (Persistence Engineer) needs commits that refuse unqualified money. These reuse existing personas and create no runtime roles.

## Acceptance Criteria Overview

- Every §23 class is declared once, with definitions and references; role-like classes do not type parties; Account is reused, not duplicated.
- Policies, terms, submissions, programs, products, endorsements and coverages have the relations the GL slice needs; each policy term belongs to exactly one account.
- GL coverage, forms, both triggers and all ten limit bases are declared; forms are scoped identifiers, never wording.
- GL limits, deductibles and retentions are registered money predicates that refuse a missing currency or basis and keep distinct bases apart.
- The complete-limit and expected-forms constraints name their consumer and stage; a missing limit never blocks a canonical commit.
- Every property declares `temporal_kind`; policy-period conventions and name kinds are declared without time-mention resolution.
- The composed release is deterministic, pins `foundation@1` exactly, carries the GL projection mapping and is activated only through a reviewed impact report.
- GL-owned Cedar Bridge and ontology-release cases, RDF round trip, PostgreSQL commits and coverage have observed proof.

The [acceptance checklist](acceptance-criteria-checklist.md) indexes every AC and its required later evidence.

## UX / Screens

No new or materially changed screen. Authoring, compile, install, impact review and activation are the F0012 command-line and service entry points. The ontology workbench is F0030 and the Entity 360 assessment panel is F0023/F0065. Each mutation story names its entry point, authority, refused states, transaction result and fresh-read proof.

## Screen Layouts (ASCII)

No UI — this feature authors ontology modules, registers predicate contracts and installs a release through existing operator command-line and service boundaries. No screen, zone or user editing flow is introduced, so Desktop/narrow layouts do not apply.

## Data Requirements

- **Modules:** `insurance-core` and `general-liability`, authored against `ontology-module-authoring/v1`, each with exact `module@version#sha256` dependencies on `foundation@1`.
- **Classes and values:** §23 classes; GL coverage; triggers; ten limit basis values; endorsement operation codes `add`, `replace`, `delete`, `amend`; any role kinds the foundation vocabulary lacks (carrier, MGA).
- **Predicates:** cardinality, value type, declared qualifiers, member-key source, basis requirement and `temporal_kind` per FactSlot property; limit, deductible and retention money values carry amount, currency and basis.
- **Identifiers:** policy number scoped by issuing carrier and term; form identifier scoped by issuer, form number and edition (ADR-0039 rule 5).
- **Constraints:** stage, consumer, applicability, severity, nonconformance action and data basis (ADR-0081 D2).
- **Release:** composed release reference, dependency lock, projection mapping (mapped or omitted with a reason for every property), term-to-predicate-key map.

Predicate namespaces and local names, term IDs, value encodings and qualifier names are Phase B decisions. F0011 offline contract delivery applies to any new or widened payload schema.

## Role-Based Access

| Principal / existing role | Validate / compile (offline) | Install release | Review impact report / activate / roll back | Read release, predicates |
|---|---|---|---|---|
| Operator at the command line (no runtime principal) | Yes — files only; no database effect | No, unless acting as a principal with `ontology_release:install` | No, unless acting as an `OntologySteward` principal | — |
| ServicePrincipal | No new authority | Existing `install` grant (ADR-0081 D5) | No | Existing scoped `read` for predicate resolution |
| OntologySteward | No new authority | No | Existing `review` and `activate` grants | Existing scoped `read` |
| TenantMember / Reviewer | No | No | No | Existing scoped `read` of installed releases |
| Unverified, nonmember, cross-tenant/KB, external broker/MGA | No access introduced | No | No | No |

F0013 adds no role, resource type or grant. Install and activation decisions use the existing F0012 audit. Broker, carrier, MGA and underwriter role classes confer no access (EX-PC-011).

## Success Criteria

All 46 ACs pass with later observed evidence. Byte-identical recompilation of the composed release; zero GL money commits without currency or basis; zero commits refused because a limit is absent; unchanged behavior of `sys` and `fnd` predicates and existing commits. PostgreSQL proves install, registry resolution and commits. At least 80% changed executable-code coverage. No latency budget is invented; compile and install times are measured and recorded.

## Risks & Assumptions

**Operator decisions at G1 (2026-12-12), recorded in the run's [gate decisions](../../../operations/evidence/runs/2026-12-11-f7db6927/gate-decisions.md):**

- **D1 delivery depth:** author the insurance-core and GL modules pinned to `foundation@1`, compile and commit the release, install it through the F0012 path, register GL predicates (money with basis) and prove FactSlot commits on PostgreSQL and the GL cases on production IRIs. No HTTP route or UI.
- **D2 insurance-core breadth:** declare all master blueprint §23 classes; FactSlot predicates only for the GL slice.
- **D3 triggers and bases:** `Occurrence` and `ClaimsMade` triggers and all ten §24 limit bases.
- **D4 expected forms:** schedule-driven. A GL package expects its declarations, the coverage form matching its trigger (CG 00 01 occurrence, CG 00 02 claims-made) and every form or endorsement its forms schedule lists; declared as a named-consumer completeness constraint that F0014 executes.

**PM assumptions for G3 review:**

- **A1 — entry points:** the F0012 command-line and service entry points are reused. No HTTP route or screen is added.
- **A2 — role classes:** Insured, Broker, Carrier, MGA and Underwriter are subclasses of `foundation.role`, played through foundation role assignments (ADR-0070); no party is typed by them. Role kinds the foundation vocabulary lacks (carrier, MGA) are added in insurance-core. `Account` is reused from foundation; `Location` specializes `foundation.place`.
- **A3 — classes outside the slice:** Quote, Binder, Renewal, Claim, Loss, Premium, Rate, Exposure, Risk and UnderwritingDecision get a definition, parents, example and regression references only. They declare no predicate, constraint or projection, and their definitions say no runtime semantics are assigned.
- **A4 — limit bases:** all ten basis values are valid values of one LimitBasis vocabulary. Each definition names the lines it usually applies to (`PerPerson` and `PerAccident` are typical of auto). No admission rule restricts a basis by coverage; a basis mismatch is the consumer's `NOT_APPLICABLE` (F0065).
- **A5 — claims-made:** `ClaimsMade` carries a retroactive-date property. Extended reporting periods and claims-made reporting rules are deferred (§107.2).
- **A6 — forms:** a form is a scoped identifier (issuer, form number, edition), not one class per form. No form wording is stored. CG 00 01 and CG 00 02 appear only as identifiers in the expected-forms rule.
- **A7 — constraint execution:** F0013 executes its constraints on example snapshots only (`example-validation`). F0014 executes expected forms on packages; F0065 applies the complete-limit precondition; F0017/F0018 execute any `canonical-admission` constraint.
- **A8 — legacy slot types:** `limit`, `each_occurrence_limit` and `general_aggregate_limit` are mapped to GL predicate keys in an inventory. No legacy row is backfilled or rewritten.
- **A9 — release scope:** one composed release (foundation@1 + insurance-core@1 + general-liability@1), installed per tenant/KB. It is activated only by an `OntologySteward` through the F0012 reviewed-report gate; no tenant is activated automatically.
- **A10 — scope guard P-2:** time conventions and name kinds are declared vocabulary and storage contract only. Time-mention resolution, alignment and automated deciders stay v0.2+.
- ADR-0039, ADR-0045, ADR-0070 and ADR-0081 remain Proposed. This feature supplies part of their evidence; acceptance is a separate operator decision.

## Dependencies

Direct: [F0012](../F0012-foundation-ontology/README.md) (foundation ontology and release runtime, Done) and [F0007](../F0007-factslot-model/README.md) (FactSlot identity and predicate registry, Done). Kernel carry-ins: F0002 authority and audit, F0008 temporal contract (ADR-0078), F0011 offline contracts. Dependency evidence references and audit-pending notes are in the run's [artifact trace](../../../operations/evidence/runs/2026-12-11-f7db6927/artifact-trace.md). Downstream consumers F0014, F0015, F0016, F0017, F0023, F0024 and F0065 are not prerequisites.

## Related Stories

| Story | Outcome | ACs |
|---|---|---|
| [F0013-S0001](F0013-S0001-author-insurance-core-vocabulary.md) | Author the insurance-core vocabulary | 7 |
| [F0013-S0002](F0013-S0002-model-policies-terms-and-product-composition.md) | Model policies, terms and product composition | 7 |
| [F0013-S0003](F0013-S0003-author-gl-coverage-forms-triggers-and-bases.md) | Author GL coverage, forms, triggers and limit bases | 6 |
| [F0013-S0004](F0013-S0004-register-qualified-gl-money-predicates.md) | Register qualified GL money predicates | 7 |
| [F0013-S0005](F0013-S0005-declare-gl-completeness-and-expected-forms.md) | Declare GL completeness and expected forms | 6 |
| [F0013-S0006](F0013-S0006-compile-install-and-activate-gl-release.md) | Compile, install and activate the GL release | 7 |
| [F0013-S0007](F0013-S0007-prove-gl-cases-and-reproducible-delivery.md) | Prove GL cases and reproducible delivery | 6 |

## Rollout & Enablement

No implementation or rollout is authorized by this planning checkpoint. The Architect authors the assembly plan, module design, ADR and KG bindings after Phase A approval. A separate plan-review precedes the feature action, which supplies runtime evidence, signoffs and completion approval.

## Sources

[BLUEPRINT](../../../BLUEPRINT.md) §§0–4.19; [master blueprint](../../../architecture/master-blueprint.md) §§13, 14, 21, 23, 24, 82, 106.3, 107, 112; the dated amendments in [README](README.md); [ontology planning handoff](../../../architecture/ontology-planning-handoff.md); [commercial P&C handoff](../../../architecture/commercial-pc-example-handoff.md); [ADR-0011](../../../architecture/decisions/ADR-0011-ontology-is-versioned-and-modular.md), [ADR-0039](../../../architecture/decisions/ADR-0039-typed-insurance-values-and-completeness.md), [ADR-0045](../../../architecture/decisions/ADR-0045-ontology-release-compatibility.md), [ADR-0064](../../../architecture/decisions/ADR-0064-time-interpretation-and-valid-time-precision.md), [ADR-0066](../../../architecture/decisions/ADR-0066-names-are-time-bounded-claims.md), [ADR-0070](../../../architecture/decisions/ADR-0070-account-party-and-role-model.md), [ADR-0077](../../../architecture/decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md), [ADR-0078](../../../architecture/decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md), [ADR-0081](../../../architecture/decisions/ADR-0081-foundation-ontology-authoring-and-release-runtime.md); [F0065 assessment contract](../../F0065-grounded-gl-guideline-assessment/assessment-contract.md); [release contract examples](../../../examples/ontology-release-contracts.md); [Cedar Bridge cases](../../../examples/commercial-pc-account/cases.md); [EX-GL-001](../../../examples/neurosymbolic-gl/README.md). No external insurance or regulatory authority is asserted; ISO form numbers are cited as identifiers only.
