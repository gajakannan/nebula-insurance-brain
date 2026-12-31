# F0065 — Grounded GL guideline assessment

**Status:** Planned — PRD, six stories, and draft assembly/contract authored 2026-09-07; runtime not started, formal review pending.
**Phase:** v0.1B
**Roadmap:** Next (after canonical commits/temporal reads; before F0024/F0025 integration acceptance)

A bounded neurosymbolic workflow interprets a policy into evidence-backed assertions, accepts qualified canonical facts, and evaluates a versioned minimum-limit guideline. The result is traceable to exact facts, rules, and evidence and supports current/historical contexts.

Read the [worked example](../../examples/neurosymbolic-gl/README.md), [PRD](PRD.md), [assessment contract](assessment-contract.md), [assembly plan](feature-assembly-plan.md), [getting started](GETTING-STARTED.md), and [status](STATUS.md). Proposed [ADR-0056](../../architecture/decisions/ADR-0056-bounded-neurosymbolic-assessment.md) records the proof obligations.

## Shipped contract carry-in: ADR-0077/ADR-0078 (2026-11-21)

F0007 and F0008 shipped [ADR-0077](../../architecture/decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md) (FactSlot identity, `fact-answer/v1`) and [ADR-0078](../../architecture/decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md) (`fact-temporal/v1`, close-only versions). Both are Accepted. The handoffs below come from those records' Consequences sections. Bind Phase B to the as-built contract (master blueprint sections 13 and 14, "As built"), not to the original sketch. The feature status is unchanged.

- The approved plan (2026-10-29) predates F0007/F0008. In the scheduled targeted plan rework (plan-review H1–H3), bind assessment inputs to the `fact-answer/v1` states, so that only `PRESENT` values evaluate and other states yield an explicit outcome, and to exact decimal-string money with currency and basis. Bind them also to ADR-0078 D9 reads for the time basis. This note does not change the approved PRD.

## Stories

| ID | Title | Status |
|---|---|---|
| [F0065-S0001](F0065-S0001-versioned-guideline-rule.md) | Versioned guideline rule | Not Started |
| [F0065-S0002](F0065-S0002-evaluate-accepted-facts.md) | Evaluate accepted facts | Not Started |
| [F0065-S0003](F0065-S0003-preserve-assessment-lineage.md) | Preserve assessment lineage | Not Started |
| [F0065-S0004](F0065-S0004-temporal-reassessment.md) | Temporal reassessment | Not Started |
| [F0065-S0005](F0065-S0005-explain-assessment-in-entity-360.md) | Explain assessment in Entity 360 | Not Started |
| [F0065-S0006](F0065-S0006-reproducible-worked-examples.md) | Reproducible worked examples | Not Started |

**Total Stories:** 6

## Statements, time, and governance scope amendment (2026-09-25)

[ADR-0068](../../architecture/decisions/ADR-0068-decision-basis-fingerprints.md) govern this planned work. Carry these requirements into the feature PRD and stories when the feature is planned; the feature status is unchanged. Examples: [statements, time, and governance](../../examples/statements-time-and-governance.md).

- Assessment records add a `basis_hash` over their exact inputs, rule version, ontology release, and evaluator version. This refines existing lineage and does not change the approved outcomes (ADR-0068).
- **v0.1 scope guard (validate finding P-2):** this feature's Phase A admits only the storage fields, contract checks, and review/display hooks listed here. Alignment, automated deciders, fingerprint-driven scheduling, and time-mention resolution that replaces template fields stay in v0.2+ unless the operator amends the scope (BLUEPRINT §4.11).

## Operator scope decision (2026-12-30)

Inputs for the pending plan rework. The approved PRD, stories and assessment contract are unchanged until that run amends them, and implementation stays blocked until then.

**H1, completion.** Move the real-model reproduction criterion out of S0006, and the matching PRD bullet, to F0024 and F0025. F0065 closes when assessments are correct on facts committed through the real F0018 service from test data. The end-to-end proof is still required before release.

**H2, trace.** Store the ADR-0071 answer-basis record inside each assessment. Defer the full execution trace to F0036/F0038, because the draft trace schema requires a graph projection that v0.1 does not have.

**H3, initiation.**

- A GL underwriter selects "Assess against guideline" on a policy's GL coverage in Entity 360. An assessment never runs automatically.
- The underwriter picks an approved guideline version. Valid and known times default to now and can be changed.
- Running an assessment needs its own permission. Permission to view the policy is not enough.
- The result is saved and is still there on reload. A retry creates no duplicate. A failed save is never shown as a result.

Source: [roadmap review, operator decisions](../../architecture/roadmap-review-2026-12-30.md). The feature status is unchanged.
