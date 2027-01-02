# F0015 — Extraction Profile compiler

**Status:** Planned — Plan rework approved (Phase A and Phase B) after plan review `2027-01-01-54fae024`; a fresh plan-review precedes the feature action (plan run `2027-01-01-ddbed5f3`)
**Phase:** v0.1A
**Roadmap:** Now

## Overview

Composable extraction profiles compile a shared base with line-of-business extensions; reinterpretation without reparse depends on them (section 8). Profiles compile behind a pipeline-neutral extraction port; the direct-baseline pipeline is the v0.1 backend.

Source: `planning-mds/architecture/master-blueprint.md` section 95 (epic roadmap) and section 115.3 (sequencing). Governing ADRs: [ADR-0015](../../architecture/decisions/ADR-0015-extraction-profiles-are-composable.md), [ADR-0016](../../architecture/decisions/ADR-0016-semantic-reinterpretation-is-incremental.md).

## Requirement-ownership amendment (2026-11-08)

The 2026-11-08 review of the master blueprint against the feature portfolio assigned these requirements to this feature (master blueprint section 106.3). Carry them into the PRD and stories when the feature is planned; the feature status is unchanged.

- ADR-0060 was Rejected by the operator on 2026-11-08. Compile profiles for the direct-baseline pipeline behind a pipeline-neutral port so a future pipeline ADR can add a backend without changing source, content or interpretation identity.

## Documents

- [PRD](PRD.md) — scope, v0.1 field list, operator decisions D1–D4 and PM assumptions A1–A15
- [Personas](personas.md)
- [Acceptance criteria checklist](acceptance-criteria-checklist.md) — 53 ACs
- [STATUS](STATUS.md)
- [GETTING-STARTED](GETTING-STARTED.md)
- [Feature assembly plan](feature-assembly-plan.md) and [extraction-profile design](extraction-profile-design.yaml) — Phase B; governing [ADR-0087](../../architecture/decisions/ADR-0087-compiled-extraction-profiles-and-released-field-mapping.md) (Proposed)

The dated amendments on this page are kept as history; the PRD carries their requirements.

The [commercial P&C teaching package](../../examples/commercial-pc-account/README.md) illustrates shared/core/GL/property module composition and different GL/property consumer requirements. It supplies planning examples only, not a selected compiler schema or support for additional runtime LOBs. Preserve the source route, package obligations, exact release context and the existing OPEN/TEMPLATE boundary.

Planning prerequisites include F0011's JSON Schema contracts, F0012's foundation ontology, and F0013's GL ontology, alongside the existing F0014, F0005, and F0001 dependencies. The compiler must consume exact releases and preserve constraint execution context, profile requirements, and evidence obligations. Settle the [proposed release contract](../../architecture/decisions/ADR-0045-ontology-release-compatibility.md) before implementation; compilation applies to the TEMPLATE route, with ontology excluded from OPEN prompts under F0066.

Packaged artifacts must preserve the release reference to the versioned predicate-to-projection mapping, including its digest and declared omissions. Graph writing remains the projection consumer's responsibility. The [synthetic interchange examples](../../examples/ontology-interchange/README.md) illustrate that boundary; they are not a compiler schema.

The feature shard is `planning-mds/kg-source/features/F0015.yaml`.

## Stories

| ID | Title | Status |
|----|-------|--------|
| [F0015-S0001](F0015-S0001-author-and-validate-extraction-profiles.md) | Author and validate extraction profiles | Not Started |
| [F0015-S0002](F0015-S0002-compile-profiles-into-reproducible-artifacts.md) | Compile profiles into reproducible artifacts | Not Started |
| [F0015-S0003](F0015-S0003-release-gl-extraction-profiles.md) | Release the GL extraction profiles | Not Started |
| [F0015-S0004](F0015-S0004-map-extracted-values-to-typed-answers.md) | Map extracted values to typed answers | Not Started |
| [F0015-S0005](F0015-S0005-budget-and-split-long-documents.md) | Budget and split long documents | Not Started |
| [F0015-S0006](F0015-S0006-run-compiled-profiles-through-one-port.md) | Run compiled profiles through one extraction port | Not Started |
| [F0015-S0007](F0015-S0007-measure-profiles-and-hand-off-to-f0016.md) | Measure the profiles and hand off to F0016 | Not Started |

**Total Stories:** 7

## Docling-Graph scope amendment (2026-09-15) — withdrawn 2026-11-08

> **Withdrawn 2026-11-08.** The operator Rejected [ADR-0060](../../architecture/decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md). Requirements below that are specific to Docling-Graph (templates, compiled Graph configuration, run-owned extraction graphs, upstream chunk/item provenance, Graph quality gates) no longer apply. Pipeline-neutral requirements (checkpoint before model, zero-reconversion reuse, honest evidence precision, idempotent authorized commit, isolation from canonical tables) still apply to the direct-baseline pipeline. The text is kept as history.

> **F0005 outcome (2026-10-28) supersedes the scope amendment below.** Graph dense was qualified live and rejected (F0005 run `2026-10-25-4020923b`, PR #30).
> - **Defaults:** `direct-baseline` and the v1 writer stay the defaults.
> - **ADR-0060 status:** **Rejected** by the operator on 2026-11-08 (the reopen decision).
> - **Plan** against the direct baseline and the accepted execution controls in [ADR-0074](../../architecture/decisions/ADR-0074-local-document-job-execution-controls.md). The Docling-Graph-specific requirements below are withdrawn.
> - **A Graph re-plan must also carry** F0005's activation preconditions (SEC-F5-M1 converter isolation, Docling ≥ 2.132 / pillow ≥ 13 requalification, the SEC-F5-L4 residual) and its qualification process fixes: commit the corpus with its generation command, write `commands.log` at execution time, retain predicted values, add a table-aware baseline, and define OCR-count semantics in the AC. Source: the [F0005 PM closeout](../../operations/evidence/runs/2026-10-25-4020923b/pm-closeout.md).

[ADR-0060](../../architecture/decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md) governed this planned work until the operator Rejected it on 2026-11-08; see the withdrawal note above.

- Compile composed base/LOB profiles into trusted Pydantic templates and explicit pipeline settings while preserving units, qualifiers, ontology mappings, and evidence requirements. Reject unsupported mappings; profile authors cannot select arbitrary Python imports.
- Version and hash the schema, template, prompt, and pipeline configuration. Exercise both fixed F0005 proof templates and compiler-produced templates against the accepted adapter.
- Budget schema/prompt/input and output tokens before every model call, including retries, repair, fill, or reconciliation. A strategy change must not silently truncate or widen scope. Measure the dense-limit case recorded in ADR-0040.

## Statements, time, and governance scope amendment (2026-09-25)

[ADR-0063](../../architecture/decisions/ADR-0063-open-statements-and-signature-alignment.md), [ADR-0065](../../architecture/decisions/ADR-0065-assertion-admission-text-origin-and-mood.md) govern this planned work. Carry these requirements into the feature PRD and stories when the feature is planned; the feature status is unchanged. Examples: [statements, time, and governance](../../examples/statements-time-and-governance.md).

- Template fields remain typed assertions on the template route. Every field that claims span precision passes the admission checks; a field that cannot be located declares coarser precision or `unresolved` (ADR-0065).
- Never place the ontology in an open-extraction prompt. The compiler serves only the template route (ADR-0063).
- **v0.1 scope guard (validate finding P-2):** this feature's Phase A admits only the storage fields, contract checks, and review/display hooks listed here. Alignment, automated deciders, fingerprint-driven scheduling, and time-mention resolution that replaces template fields stay in v0.2+ unless the operator amends the scope (BLUEPRINT §4.11).

## Operator scope decision (2026-12-30)

- This feature owns the released mapping from extraction field to predicate key, limit basis and typed answer. F0018 had handed it to F0024, after the features that need it.
- Without the mapping, F0018 refuses every extracted value, including one a reviewer corrected. Do not weaken that check.
- The v0.1 field list is:

| Document | Fields |
|---|---|
| Declarations | Named insured, issuing carrier, policy number, effective and expiration dates, coverage form and edition, coverage trigger, retroactive date if claims-made, each-occurrence limit, general aggregate, products-completed operations aggregate, deductible or retention |
| Endorsement | Policy number, carrier, form number and edition, effective date, type of change, affected coverage, new limit and its basis |
| Forms schedule | Form number and edition for each listed form |

- The endorsement effective date serves F0019 and F0025. The forms schedule lets F0023 show an incomplete policy package.
- Phase B settles how named insured and carrier map, because the ontology models them as roles, and checks every other field against a released predicate.
- Out of v0.1: locations, class codes, premium, additional insureds, exclusion wording and loss runs.

Source: [roadmap review, second review](../../architecture/roadmap-review-2026-12-30.md). The feature status is unchanged.
