# Knowledge graph maintenance — 2026-12-11

Requested follow-up to the archived Nebula Agents F0010 review. This is product-owned
metadata/documentation maintenance on `nebula-insurance-brain`, based on `5e1f3535dbc1bb0b7bda6732a06c85a7893b555b`.
No new feature implementation or retrospective lifecycle approval is claimed.

## Role responsibilities

The same Codex session applied the in-place Nebula roles sequentially; these are role-scoped
checks, not independent-agent signoffs.

| Role | Work performed |
|---|---|
| Architect | Verify raw source; own semantic nodes and exact existing bindings; compile projections. |
| Product Manager | Reconcile feature/story coverage and existing policy/scope edges. |
| Technical Writer | Correct source/generated ownership and reproducible command guidance. |
| Quality Engineer | Execute existing KG suite, strict validators, tracker structure and bounded routing smokes. |
| Security | No runtime policy, auth or boundary change; existing policy edges only. |

## Repairs

Architect added nine planning-only ADR bindings to their real decision documents; these
ADRs were already governed-by references in excluded future feature shards, which the
orphan checker deliberately does not traverse. Their status and all 49 feature exclusions
remain unchanged. In particular ADR-0048 and ADR-0067 remain Proposed.

Product Manager connected existing content ingestion/interpretation and ontology
install/read/review/activation policy nodes to their owning F0005/F0012 features.
Architect bound API settings and shared test fixtures under runtime foundation, the worker
outbox projector under temporal commit, and shell test support under browser-session BFF.

Technical Writer added the generated-graph entry point and corrected inherited source
ownership/census text. Both directories remain stages of the F0006/F0010 pipeline.

## Measured result

| Signal | Before | After |
|---|---:|---:|
| Orphan nodes | 15 | 0 |
| Unbound caller files flagged by coverage gate | 4 | 0 |
| Coverage-gap call sites | 29 | 0 |
| Mapped features | 20 | 20 |
| Mapped stories | 88 | 88 |
| Explicitly excluded features | 49 | 49 |
| Code bindings | 73 | 82 |
| Extracted symbols | 7430 | 7462 |

Zero gaps means the current detected incoming-call coverage gate passes; it is not a
claim of 100% repository coverage or complete semantic correctness. Exact baseline items
and their verified current bindings/references are in [dispositions.json](dispositions.json).

## Executed verification

- [Generation commands](generate-commands.json): compile, symbols, decisions and coverage regenerated.
- [Strict verification commands](verify-commands.json): shard validation, reproducibility,
  symbols, decisions, drift, orphan-as-error and coverage-gap-as-error checks all pass.
- [Existing KG suite](kg-tests.log): `234 passed, 1 skipped in 53.30s`. No production tooling or application code changed.
- [Tracker structure](tracker-structure.log): passes with feature-evidence validation explicitly
  skipped because this task neither reopens completed features nor requests a lifecycle acceptance audit.
- [Routing and scope checks](smoke-checks.json): bounded output, fresh complete extraction index,
  no binding gaps, and expected production/ADR paths present. Budget-truncated responses remain
  explicitly partial. Git diff confirms runtime source, raw contracts, ADRs and actual policy unchanged.

Raw command outputs are preserved alongside this record. The [baseline log](baseline-validation.log)
was captured during the preceding read-only review. Compiler and current validator warnings
remain visible in those logs.

## Retained dispositions and limits

- The two unused vocabulary edges (`validated_by`, `supersedes`) remain declared. This
  maintenance does not fabricate relationship evidence just to remove those warnings.
- Compile diagnostics retain name similarities and overlapping bindings where shared
  files genuinely serve multiple nodes; these are advisory, not duplicate authored stores.
- The 49 excluded planned features remain excluded. Planning bindings do not establish
  feature readiness, ADR acceptance, delivered code or approval.
- Optional real C# extractor coverage is skipped in this product checkout: no built
  CSharpSymbols DLL is present. Brain has no bound C# source; required Python/TypeScript
  extraction and freshness pass. Existing test output records one skip.

The [product guide](../../../knowledge-graph/README.md) explains authoring and regeneration.
