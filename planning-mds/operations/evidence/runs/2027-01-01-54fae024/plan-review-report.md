# Plan Review — F0015 Extraction Profile compiler

Run `2027-01-01-54fae024` · scope `feature` · target `F0015` · reviewed commit `2726666` · plan run `2027-01-01-ddbed5f3`

## Decision

**CONDITIONALLY READY** — 0 critical, 2 high, 5 medium, 2 low.

The scope, decisions, field mapping and release design are ready. Two interfaces still need a rule before the build starts: how repeated rows and values are matched to the page, and what the worker hands to F0016. Fix both in a short plan rework, or record an explicit risk acceptance with an owner and date.

**Independence.** This review ran in the session that wrote the plan, with one model covering all three roles. The action prefers a fresh session. To compensate, findings rest on source files and on checks run here, not on the plan's own statements. A second reviewer may still find more.

## Findings By Severity

### High

**H1 — The evidence rules lose a form that is listed twice** (Architect)
- **Where:** `extraction-profile-design.yaml` `runtime_rules.evidence.several` and `combine.rows`; assembly plan Step 5, items 4–5; S0005 AC5.
- **Problem:** AC5 says a form printed twice stays twice. The design merges "rows with the same evidence location". A form number printed twice has no unique location, and the field has no labels, so both rows are `unresolved` and look the same. Applying the written rules to a four-row schedule returns three rows (`artifacts/test-results/evidence-rule-check.txt`).
- **Also:** each field is located alone. An edition such as `12 19` that appears on several rows is `unresolved` even when its own form number is unique, so many ordinary rows would go to review.
- **Needed:** a rule that locates a repeated group as a row, matches returned rows to printed rows in order, and never merges rows without a location. Because the planned parts do not share units, the merge rule may not be needed at all. Add a duplicate-form fixture.

**H2 — The worker's delivery contract is not defined** (Code Reviewer, Architect)
- **Where:** assembly plan Step 6, item 5 ("hand over the result"); Step 1–6 signatures; S0005 Interaction Contract; S0006 AC1–AC4; ADR-0087 D6.
- **Problem:** the plan names a delivery component, `PartResult`, `Part`, `BackendIdentity` and `extraction-outcome-v1`, but gives no signature or fields for them. It does not say how a delivered job finishes, retries or recovers an earlier attempt. S0005 says the call plan and token counts are recorded with the interpretation result, but `InterpretationResult` forbids extra fields and has none for them (`brain_contracts/result.py:92`).
- **Impact:** the implementer would invent the contract that F0016 is planned against, and F0016 planning can start now.
- **Needed:** the outcome schema fields, the delivery protocol, where the plan record lives in F0015, and job completion behavior with a delivery component.

### Medium

**M1 — Migration 0023 omits its runtime companions** (Code Reviewer). `runtime_scope.py:33` pins `SCHEMA_REVISION = "0022"` and startup refuses any other head, so every API and worker login would stop after 0023. `test_f0018_runtime_roles.py:167` and `:235` also compare the live tables with the 0022 matrix and the table documented for operators. The plan's modified-files table lists none of these. Add the constant, the role-matrix source, its test and `docker/runtime-roles-runbook.md`, and state the deployment order.

**M2 — The new package cannot use the loader it is told to use** (Architect). Step 1 says to parse with the existing strict YAML loader. That loader is in `brain_ontology/authoring.py:154`, while ADR-0087's design makes `brain_ontology` depend on the new package, which may depend only on `brain-domain` and `brain-contracts`. This is a cycle. Name where the loader and its error collector will live.

**M3 — Value matching is not specified, although it now decides answers** (Architect). `VALUE_UNLOCATED` removes an answer. The design does not say whether matching ignores case or whitespace, or whether a table value must equal the whole cell, as today's `ground_value` requires. A cell reading `$1,000,000 per occurrence` could be an answer or a refusal. It also does not say which component of a money value with a printed basis must be located.

**M4 — The pypdf upgrade has no queue step** (DevOps). The pypdf version is part of the v2 recipe (`conversion_recipe.py:24`). Accepted documents keep their stored recipe and are not reconverted. Queued documents not yet converted are refused with `ParserMigrationRequired` (`content_workflow.py:106`). Add a step to drain or resubmit them.

**M5 — The integration list is incomplete** (Code Reviewer). Missing: `engine/pyproject.toml` dependencies and sources, the `mypy` list and a coverage gate for the new package in `ci-gates.yml`, the neuron path dependency, and `brain_ontology/profiles.py`, which owns the document-profile `extraction` binding.

### Low

**L1 — Products aggregate location.** With the common wording "General Aggregate Limit (Other Than Products-Completed Operations)", the products label matches two lines. If both amounts are equal, the products aggregate is always `unresolved`. The result is safe but sends a standard page to review. Consider excluding a line that carries another field's label.

**L2 — Unneeded read grant.** Copying the `document_profile` grants gives `brain_app` SELECT on `extraction_profile`, and no API reader is planned. Grant only what the worker and installer need.

## Product Readiness

Ready. The PRD, exclusions and decisions D1–D4 are explicit. All seven stories have testable criteria, edge cases and interaction contracts. Mutation paths name their entry point, persistence evidence, refusals and audit. "No UI" is justified: there is no route or screen. R1–R7 are visible in the stories and confirmed by the operator. H1 is a design conflict with S0005 AC5; the criterion itself is clear.

## Architecture Readiness

Ready except H1, H2, M2 and M3. ADR-0087 is Proposed and correctly separate from accepted decisions. The unchanged F0018 check, release digests, tenant scope and early-activation refusal are consistent with the code read.

**Budget, newly checked.** With the pinned Phi-4-mini tokenizer and an approximate prompt header, the static prompt and schema use 651, 404 and 203 tokens, leaving 2,933 to 3,381 for text. Estimated answers use at most 334 of 512 output tokens, including 12 form rows. The plan's limits are workable.

## Buildability Challenge

The slice is coherent and the build order is sound, but it is large: seven steps, seven roles, one migration, one release and a major dependency upgrade. Step 0 should be its own commit. A dry run resolves pypdf 6.21.4 to 7.4.2; API compatibility is untested. Highest-risk areas: `document_worker.py`, `submission.py`, the release compiler and migration 0023. H2, M1 and M5 need fixing for a clean handoff.

## Product Review Criteria

| Rule ID | Outcome | Planning evidence |
|---|---|---|
| BRAIN-SCOPE | Pass | PRD Scope & Boundaries; 53 criteria |
| BRAIN-AUTHORITY | Pass | ADR-0087 status; assembly plan header |
| BRAIN-EVIDENCE | Gap (H1, M3) | Design `runtime_rules.evidence`; S0006 AC5 |
| BRAIN-PARSE-ONCE | Pass | S0006 AC3; accepted recipes preserved (M4 covers queued work) |
| BRAIN-TEMPORAL | Not applicable | No assertion or fact is written (D1; Plan Review Notes) |
| BRAIN-AUTHORIZATION | Pass, with L2 | Step 3 row security; cross-tenant test in Security |
| BRAIN-BUILDABILITY | Gap (H2, M1, M2, M5) | Assembly plan Steps 1, 3 and 6 |
| BRAIN-EXAMPLES | Pass | EX-EXTPROF-001–005; reproduction planned in Step 7 |

## Validation Evidence

PR2 results are in `lifecycle-gates.log` and `commands.log`. Checks run for this review are in `artifacts/test-results/`: `evidence-rule-check.txt`, `token-budget-check.txt` and `schema-revision-pin.txt`. The rule check applies the design text to synthetic rows; it is not a test of product code, which does not exist yet.

## Artifact Trace

See `artifact-trace.md`. No planning, graph, tracker or product file was changed.
