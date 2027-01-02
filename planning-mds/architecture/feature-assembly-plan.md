# Feature assembly index

Per-feature plans are authoritative for their approved scope. Planning does not imply implementation or architecture approval.

| Feature | Assembly plan | Sequence / boundary |
|---|---|---|
| F0001 | [Archived foundation](../features/archive/F0001-repository-and-engineering-foundation/feature-assembly-plan.md) | Historical foundation; use current source/accepted ADR evidence for as-built details |
| F0002 | [Tenancy and AuthX kernel](../features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/feature-assembly-plan.md) | Six stories after F0001; F0005 worker is an impacted consumer; Phase B design approved 2026-09-25; runtime unstarted |
| F0064 | [Repository instructions and planning-check adoption](../features/archive/F0064-repository-instructions-and-planning-check-adoption/feature-assembly-plan.md) | Done / Archived 2026-11-14 — feature run `2026-11-14-3325803a`; verification-only with documentation repairs; 23/23 ACs re-verified at pin `d90bbb6`; outside the runtime epic sequence |
| F0065 | [Grounded GL assessment](../features/F0065-grounded-gl-guideline-assessment/feature-assembly-plan.md) | Downstream consumer of F0002 current authority; separately governed plan |

| F0004 | [Content artifact model](../features/archive/F0004-content-artifact-model/feature-assembly-plan.md) | All four stories implemented in run 2026-10-17-8a6cc79f; G4 approved 2026-10-21; all required signoffs and G7 passed; activation limits retained |

| F0006 | [Assertion semantics and admission](../features/archive/F0006-assertion-plane-origin-and-interpretation-basis/feature-assembly-plan.md) | Bounded implementation in run `2026-11-02-5a00b0ff`: additive migration 0011 and source-bound storage/admission/current-consumer proof (336 unique final-lane cases: 306 engine, 15 importer, ten recovery, five content-worker); v1 defaults retained; trusted local synthetic fixtures only; ADR-0065/0075 remain Proposed; no live producer or production activation |

## Governed retrieval planning sequence (2026-11-06)

The [design amendment](governed-evidence-retrieval-design.md) is a cross-feature planning input, not an approved assembly plan. F0035 Phase A may clarify the need first; F0033/F0034 projection/checkpoint contracts settle before F0035 Phase B approval; production F0033/F0034 adapters precede F0035 integration; F0036 binds the retrieval interface and exact answer-model budget afterward. QE/PM establish the benchmark runner before implementation measurements. Each feature's plan action must produce its own PRD, stories, contracts and assembly plan.

F0067 reads the resulting trace events later; it does not gate emission. F0068 at v0.4+ owns conditional spectral/heat work after baseline measurement and a separate experiment decision. F0061 retains its existing scope. See Proposed [ADR-0076](decisions/ADR-0076-governed-graph-assisted-evidence-retrieval.md) and handoff PR-01–09 for role ownership and proof conditions.

| F0007 | [FactSlot model](../features/archive/F0007-factslot-model/feature-assembly-plan.md) | Done / Archived 2026-11-10 — approved remediation run `2026-11-09-81798e61`; all seven findings resolved; additive0013; current raw regression/review evidence |
| F0008 | [Bitemporal canonical facts](../features/archive/F0008-bitemporal-canonical-facts/feature-assembly-plan.md) | Done / archived 2026-11-19 (second remediation run `2026-11-19-8cfcd0ff`; earlier `2026-11-18-bce4909b`, `2026-11-17-1a4ae2f0`); migrations 0014–0015 implemented; ADR-0078 proof gates met, still Proposed |

| F0011 | [JSON Schema contract system](../features/archive/F0011-json-schema-contract-system/feature-assembly-plan.md) | Phase A and Phase B approved in plan run `2026-11-20-ccb1bd39`; six stories/41 ACs; offline shared bundle and source-gated cross-language conformance; no runtime yet |

| F0009 | [Provenance and correction lineage](../features/archive/F0009-provenance-and-human-correction-lineage/feature-assembly-plan.md) | Done / Archived 2026-11-25 in feature run `2026-11-24-08701e37` (G0–G8); planned in `2026-11-24-bfdbbf04` with rework `2026-11-24-c32acf46`; six stories/41 ACs; migration 0016; ADR-0080 Proposed, proofs met |
| F0012 | [Foundation ontology](../features/archive/F0012-foundation-ontology/feature-assembly-plan.md) | Done / Archived 2026-11-26 in feature run `2026-11-26-54387a08` (G0–G8); planned in `2026-11-25-120320e9`; seven stories/46 ACs; migration 0017; ADR-0081 Proposed, proofs met |
| F0013 | [Insurance Core GL ontology](../features/archive/F0013-insurance-core-gl-ontology/feature-assembly-plan.md) | Feature run `2026-12-11-b713d54f` at G0 after independent plan-review `2026-12-11-20ef65d0` READY; insurance-core and GL modules on shipped foundation@1; qualifier declarations and answer-boundary basis guard; no new route, screen, migration or grant; ADR-0084 Proposed |
| F0014 | [Document Profile model](../features/archive/F0014-document-profile-model/feature-assembly-plan.md) | Done / Archived 2026-12-19 in feature run `2026-12-18-bfac554b` (G0–G8); planned in `2026-12-17-0595a5ba`, rework `2026-12-17-7291e063`; eight stories/57 ACs; `insurance-documents@1` on `insurance-gl@1`; migration 0020; two read routes; ADR-0085 Accepted |
| F0015 | [Extraction Profile compiler](../features/F0015-extraction-profile-compiler/feature-assembly-plan.md) | Planned in run `2027-01-01-ddbed5f3`; rework `2027-01-01-7e900ab2` approved (Phase A and Phase B); fresh plan-review next; [ADR-0087](decisions/ADR-0087-compiled-extraction-profiles-and-released-field-mapping.md) Proposed |

## F0018 canonical commit boundary

**Done / Archived 2026-12-29** in feature run `2026-12-28-90eafada`. Migrations 0021 and 0022 exist but were not applied to a shared database. The next paragraph is the planning record.

[Feature assembly plan](../features/archive/F0018-canonical-commit-service-and-action-authorization/feature-assembly-plan.md): Phase A approved (10 stories/70 ACs); Phase B source-authority/coordinator/runtime-isolation design approved with `approve-phase-b` on 2026-12-27 and amended by rework run `2026-12-28-1668e166`, re-approved by operator `approve-phase-b` on 2026-12-28. The amendment adds the `neuron/` worker cutover (AI Engineer). Run `2026-12-28-75fa138e` adds version 2 of the commit request contract with version 1 unchanged, re-approved by operator `approve-phase-b` on 2026-12-28. ADR-0086 remains Proposed and 0021/0022 remain undeployed. Direct prerequisites F0002/F0007–F0011 are archived; F0019/F0020/F0022/F0065 consume its boundary. No runtime or consumer completion is claimed.
