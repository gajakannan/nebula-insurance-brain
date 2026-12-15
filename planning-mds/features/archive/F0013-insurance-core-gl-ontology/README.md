# F0013 — Insurance Core GL ontology

**Status:** Archived (Done)
**Phase:** v0.1A
**Roadmap:** Completed 2026-12-12
**Planning:** plan run `2026-12-11-f7db6927` (A+B, new) — Phase A approved 2026-12-12 (operator reply `approve phase a`; G1 decisions D1–D4, assumptions A1–A10 as written); Phase B drafted 2026-12-12 ([assembly plan](feature-assembly-plan.md), proposed [ADR-0084](../../../architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md)), approved 2026-12-12 (`approve-phase-b`; story amendments R1–R3 confirmed) and re-approved in Phase B rework run `2026-12-11-55bce0f4` (ADR-0084 D3 answer-boundary basis check; R4). See [PRD](PRD.md), [STATUS](STATUS.md) and [personas](personas.md).

## Overview

The General Liability module of the insurance core ontology supplies the coverage, limit, and trigger concepts the v0.1 slice extracts (sections 23, 24, 107).

Source: `planning-mds/architecture/master-blueprint.md` section 95 (epic roadmap) and section 115.3 (sequencing). Governing ADRs: [ADR-0011](../../../architecture/decisions/ADR-0011-ontology-is-versioned-and-modular.md), [ADR-0039](../../../architecture/decisions/ADR-0039-typed-insurance-values-and-completeness.md).

## GL authoring prerequisites (2026-10-06)

This feature depends on [F0012](../F0012-foundation-ontology/README.md), in addition to F0001. Author the GL vocabulary against its stable identity, semantics, constraint execution, and release contracts. [ADR-0045](../../../architecture/decisions/ADR-0045-ontology-release-compatibility.md) remains Proposed.

- Pin the exact foundation module version in each GL release. Define GL terms, typed values, applicability, qualifiers, and missing-value behavior with worked and boundary cases.
- State which GL rules infer conclusions and which validate data for a named consumer and lifecycle stage. The section 82 `min_cardinality` example is a completeness requirement for the consumer requesting a complete limit; it does not reject every commit with no extracted limit. F0065 returns `UNKNOWN` when required limit inputs are missing.
- Include constraint and profile/evidence requirements in release metadata. A logical ontology module alone is insufficient to package a GL extraction profile. Ontology material stays out of OPEN extraction prompts under F0066; F0015 governs TEMPLATE compilation.
- Specify the GL relation-to-AGE projection mapping with F0012's release contract; `hasLimit`, `hasForm` and `hasTrigger` need declared predicate IDs, edge labels, direction and source lineage. Review the [interchange examples](../../../examples/ontology-interchange/README.md) before freezing vocabulary or mappings.

Contracts and examples: [release records](../../../architecture/data-model.md#proposed-ontology-release-records-f0012f0013-adr-0045), [assessment contract](../../F0065-grounded-gl-guideline-assessment/assessment-contract.md), and [ontology release cases](../../../examples/ontology-release-contracts.md). The PRD must assign the owning stories; this amendment does not change feature status or delivery phase.

## Requirement-ownership amendment (2026-11-08)

The 2026-11-08 review of the master blueprint against the feature portfolio assigned these requirements to this feature (master blueprint section 106.3). Carry them into the PRD and stories when the feature is planned; the feature status is unchanged.

- **Dependencies:** F0007, F0012 (previously F0001, F0012).
- Apply ADR-0039 to GL limits (amount, currency, per-occurrence/aggregate basis) and scoped identifiers, and list the GL forms a package is expected to contain so F0014 can report INCOMPLETE packages.

## Shipped contract carry-in: ADR-0077/ADR-0078 (2026-11-21)

F0007 and F0008 shipped [ADR-0077](../../../architecture/decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md) (FactSlot identity, `fact-answer/v1`) and [ADR-0078](../../../architecture/decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md) (`fact-temporal/v1`, close-only versions). Both are Accepted. The handoffs below come from those records' Consequences sections. Bind Phase B to the as-built contract (master blueprint sections 13 and 14, "As built"), not to the original sketch. The feature status is unchanged.

- The GL predicates (limits, retentions, coverages) register here with cardinality, value type, declared qualifiers and basis requirements (ADR-0077 D2/D3). Money requires a basis where the predicate declares one (`BASIS_REQUIRED`).
- Activate `temporal_kind` for GL predicates where needed (ADR-0078 D10).

## Documents

### Commercial P&C teaching expansion (2026-10-08)

The [Cedar Bridge example](../../../examples/commercial-pc-account/README.md) compares standalone GL with a BOP's liability and property sections, alongside auto/umbrella and unissued WC/inland-marine requests. Carry its distinction between product/package and coverage line, scoped party roles, carrier-qualified policy identity, qualified money and source lineage into the insurance-core/GL plan. The additional lines are illustrative future breadth, with runtime owners/releases still to be assigned; they do not widen F0013's GL delivery commitment or F0065's operation. See [the planning handoff](../../../architecture/commercial-pc-example-handoff.md).

Phase A of plan run `2026-12-11-f7db6927` authored the [PRD](PRD.md), [personas](personas.md), [STATUS](STATUS.md), [acceptance checklist](acceptance-criteria-checklist.md) and seven stories. Phase B added the [assembly plan](feature-assembly-plan.md), [GETTING-STARTED](GETTING-STARTED.md) and the [insurance-core](insurance-core-module-design.yaml) and [general-liability](general-liability-module-design.yaml) module designs. The feature shard is `planning-mds/kg-source/features/F0013.yaml`.

## Stories

| ID | Title | Status |
|----|-------|--------|
| [F0013-S0001](F0013-S0001-author-insurance-core-vocabulary.md) | Author the insurance-core vocabulary | Draft |
| [F0013-S0002](F0013-S0002-model-policies-terms-and-product-composition.md) | Model policies, terms and product composition | Draft |
| [F0013-S0003](F0013-S0003-author-gl-coverage-forms-triggers-and-bases.md) | Author GL coverage, forms, triggers and limit bases | Draft |
| [F0013-S0004](F0013-S0004-register-qualified-gl-money-predicates.md) | Register qualified GL money predicates | Draft |
| [F0013-S0005](F0013-S0005-declare-gl-completeness-and-expected-forms.md) | Declare GL completeness and expected forms | Draft |
| [F0013-S0006](F0013-S0006-compile-install-and-activate-gl-release.md) | Compile, install and activate the GL release | Draft |
| [F0013-S0007](F0013-S0007-prove-gl-cases-and-reproducible-delivery.md) | Prove GL cases and reproducible delivery | Draft |

**Total Stories:** 7

## Statements, time, and governance scope amendment (2026-09-25)

[ADR-0064](../../../architecture/decisions/ADR-0064-time-interpretation-and-valid-time-precision.md), [ADR-0066](../../../architecture/decisions/ADR-0066-names-are-time-bounded-claims.md) govern this planned work. Carry these requirements into the feature PRD and stories when the feature is planned; the feature status is unchanged. Examples: [statements, time, and governance](../../../examples/statements-time-and-governance.md).

- Declare `temporal_kind` on every GL property, and declare the name properties and name kinds (ADR-0064, ADR-0066).
- Model policy-period time-of-day and time-zone conventions so that documents can declare them in their time context.
- **v0.1 scope guard (validate finding P-2):** this feature's Phase A admits only the storage fields, contract checks, and review/display hooks listed here. Alignment, automated deciders, fingerprint-driven scheduling, and time-mention resolution that replaces template fields stay in v0.2+ unless the operator amends the scope (BLUEPRINT §4.11).

## Feature Delivery

**Archived:** 2026-12-12. Feature run `2026-12-11-b713d54f` delivers all seven stories / 46 ACs. See [PM closeout](../../../operations/evidence/runs/2026-12-11-b713d54f/pm-closeout.md), [test proof](../../../operations/evidence/runs/2026-12-11-b713d54f/test-execution-report.md), [signoff ledger](../../../operations/evidence/runs/2026-12-11-b713d54f/signoff-ledger.md), and [KG reconciliation](../../../operations/evidence/runs/2026-12-11-b713d54f/kg-reconciliation.md). Completion adds no production activation. **Re-proved and superseded** by drift-reconcile run `2026-12-13-bc44f6c0` (after feature review `2026-12-13-89b8cdfd`): see its [PM closeout](../../../operations/evidence/runs/2026-12-13-bc44f6c0/pm-closeout.md) and [review report](../../../operations/evidence/runs/2026-12-13-89b8cdfd/feature-review-report.md). ADR-0084 was accepted on 2026-12-14.
