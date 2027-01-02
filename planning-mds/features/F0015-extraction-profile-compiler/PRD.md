# F0015 — Extraction Profile compiler

**Feature ID:** F0015
**Feature Name:** Extraction Profile compiler
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Plan rework `2027-01-01-7e900ab2` approved after plan review `2027-01-01-54fae024`: Phase A amendments R8–R11 re-approved by operator token `approve-phase-a`, Phase B by `approve-phase-b`. Earlier approvals: Phase A approved by operator token `approve-phase-a` (plan run `2027-01-01-ddbed5f3`); Phase B approved by operator token `approve-phase-b` ([assembly plan](feature-assembly-plan.md), proposed [ADR-0087](../../architecture/decisions/ADR-0087-compiled-extraction-profiles-and-released-field-mapping.md); story amendments R1–R7)
**Plan Run:** `2027-01-01-ddbed5f3` (A+B, new)

## Feature Statement

**As a** document intelligence engineer and domain steward
**I want** extraction profiles that are authored as reviewed data, composed from a shared base and line-of-business extensions, compiled into reproducible artifacts, and released with the mapping from each field to its ontology meaning
**So that** a value read from a policy document can become evidence for a fact, and a value Nebula cannot read safely is refused by name instead of guessed.

## Business Objective

- **Goal:** deliver composable extraction profiles ([ADR-0015](../../architecture/decisions/ADR-0015-extraction-profiles-are-composable.md)) that support reinterpretation without reparse ([ADR-0016](../../architecture/decisions/ADR-0016-semantic-reinterpretation-is-incremental.md)), and the released field mapping the operator assigned to this feature on 2026-12-30.
- **Baseline:** two hand-written proof templates read five declarations fields. Only `gl-declarations` is bound, to two limit fields. Endorsements and forms schedules run content-only. Extracted field names support no fact, so F0018 refuses every extracted value.
- **Target:** all 53 ACs across seven stories have observed evidence in the later feature run. Every field of the v0.1 list has one released outcome. Zero model calls exceed the context, zero documents are silently cut, and zero unreadable or disputed values become typed answers.

## Problem Statement

Nebula can convert a document, select a profile and call a local model, but the result is a raw field name and a printed string. The F0018 commit check needs the exact predicate, basis and typed answer, and correctly refuses anything less. F0016 cannot emit a mapping that does not exist, F0019 and F0025 have no endorsement effective date, and F0023 cannot show an incomplete package without forms-schedule rows. The templates are also Python code, so a domain steward cannot review what a field means, and a document longer than the model context is not read at all.

## Scope & Boundaries

**In Scope (MVP):**

1. An extraction-profile authoring contract with offline validation: fields, instructions, predicate mapping, limit basis, code lists, reading conventions, evidence requirements and composition.
2. A deterministic compiler that produces a JSON Schema, prompt, mapping and pipeline configuration, each with its own digest, plus the release, constraint-context and projection-mapping references.
3. Released GL declarations, endorsement and forms-schedule profiles in a new composed ontology release, with impact reporting. The release is installable and stays inactive (D1).
4. A released mapping from printed value to predicate key, basis and typed answer, or one named refusal, proven against the unchanged F0018 check.
5. Token budgeting before every model call, and splitting of long documents of every v0.1 type with a fixed rule for combining answers (D3).
6. A pipeline-neutral extraction port with direct-baseline as the only production backend; verified loading of compiled profiles by the worker; retirement of `enqueue_extraction` (CR-F14-01).
7. A synthetic three-document-type corpus, one live local-model measurement without an accuracy gate (D4), worked examples and a handoff to F0016 and F0017.

**Out of Scope:**

- Storing mapped assertions, interpretation-run lifecycle, drops and absence scopes (F0016), and activating the new release in a shared knowledge base (D1).
- Resolving named insured, carrier, form and coverage text to entities (F0017).
- Changing or relaxing the F0018 source check.
- The `OPEN` and `TEMPLATE_AND_OPEN` routes (F0066); ontology content in any prompt.
- Locations, class codes, premium, additional insureds, exclusion wording, loss runs, and other lines of business.
- Accuracy thresholds (F0026) and the integrated real-model proof (F0024).
- A profile editing screen (F0031), API routes, and a second production pipeline.
- Alignment, automated deciders, fingerprint-driven scheduling and time-mention resolution (BLUEPRINT §4.11 scope guard).

## v0.1 Field List

Operator decision of 2026-12-30. The last column is the Phase A expectation; Phase B checks each row against a released predicate.

| Document | Field | Expected outcome kind |
|---|---|---|
| Declarations | Named insured | Entity reference, unresolved until F0017 |
| Declarations | Issuing carrier | Entity reference, unresolved until F0017 |
| Declarations | Policy number | Identifier, scoped by the carrier (Phase B) |
| Declarations | Effective date, expiration date | Date |
| Declarations | Coverage form and edition | Form number and edition text; the coverage link is an entity reference |
| Declarations | Coverage trigger | Code |
| Declarations | Retroactive date, if claims-made | Date |
| Declarations | Each-occurrence limit | Money, each-occurrence basis |
| Declarations | General aggregate | Money, general-aggregate basis |
| Declarations | Products-completed operations aggregate | Money, products-completed-operations-aggregate basis |
| Declarations | Deductible or retention | Money, basis as printed |
| Endorsement | Policy number, carrier | As for declarations |
| Endorsement | Form number and edition | Form number and edition text |
| Endorsement | Effective date | Date |
| Endorsement | Type of change | Code |
| Endorsement | Affected coverage | Entity reference, unresolved until F0017 |
| Endorsement | New limit and its basis | Money, basis as printed |
| Forms schedule | Form number and edition for each listed form | Repeated pair |

## Personas

See [personas.md](personas.md). Sameer (Domain Steward) authors and releases profiles. Mateo (Document Intelligence Engineer) runs them and reads the measurements. Rosa (Business Reviewer) and Priya (GL Underwriter) benefit later, when F0016 stores mapped values.

## Acceptance Criteria Overview

- A profile validates only when every field has a released predicate or a declared omission, and its conventions are stated.
- Compilation is byte-identical, composes a shared base with extensions and keeps ontology content out of the prompt.
- The new composed release binds all three document types, leaves older releases byte-identical and stays inactive.
- Every printed value ends as a typed answer, not stated, or one named refusal; the unchanged F0018 check accepts the typed answers for the matching slot only.
- No call exceeds the model context; long documents are read completely in parts; parts that disagree give no answer.
- The worker verifies digests, reinterprets without reparse and has no unselected entry point.
- A live measurement reports every field and every wrong answer.

The [acceptance checklist](acceptance-criteria-checklist.md) indexes every AC and its required later evidence.

## UX / Screens

No new or changed screen. Authoring, release and measurement use command-line entry points. Extraction runs inside the existing worker.

## Screen Layouts (ASCII)

No UI — no layout applies.

## Data Requirements

- **Authored profile:** identity, version, fields, mapping, conventions, composition, sources.
- **Compiled artifacts:** JSON Schema, prompt, mapping, pipeline configuration, references and digests.
- **Extraction result:** call plan, token counts, field values with evidence precision, combination outcome, partial flag, interpretation identity.
- **Mapped outcome:** predicate key, subject kind, typed answer with basis, convention applied, or refusal reason with printed text.

F0015 stores no assertion, fact or review item. Whether the release installation needs a database change is a Phase B decision.

## Role-Based Access

| Role | Author / validate / compile | Install release | Activate release | Run extraction |
|---|---|---|---|---|
| Contributor | Yes, offline in the repository | No | No | Synthetic data, locally |
| `OntologySteward` | Yes | Existing F0012 authority | Existing F0012 authority; not exercised by F0015 | No |
| Worker `ServicePrincipal` | No | No | No | Own jobs, one tenant and knowledge base |
| Business reader or reviewer | No | No | No | No |

No new role, route or business-write permission.

## Success Criteria

- Every AC has observed proof. Every v0.1 field has a documented outcome.
- Zero silent truncations, invented entity identifiers, default conventions or silently resolved disagreements.
- Existing releases and recorded jobs are unchanged.
- The live measurement is published with every wrong answer. It carries no pass mark (D4).

## Risks & Assumptions

### Operator decisions (G1, 2027-01-01)

| ID | Decision |
|---|---|
| D1 | F0015 compiles, releases and proves the mapping without saving assertions. The new release stays inactive until F0016 can store its output. |
| D2 | Each released GL profile declares that "$" means USD and that numeric dates are month/day/year. An explicit other currency on the page wins. |
| D3 | Long documents of every v0.1 type are split into budgeted calls. |
| D4 | Accuracy on the synthetic corpus is measured and reported, with no pass mark. F0026 owns release thresholds. |

### PM assumptions (approved with Phase A)

| ID | Assumption |
|---|---|
| A1 | A profile has one base and optional extensions. An extension only adds fields; it never redefines one. |
| A2 | Deductible and retention are separate answers, chosen by the word the page prints. Without a printed basis there is no answer. |
| A3 | When parts of one document give different answers for a single-answer field, there is no answer. All candidates are kept for a reviewer. |
| A4 | If any part fails, answers already found are kept, and fields without an answer are "not processed", never "not stated". |
| A5 | If one block or table row is too large for a call on its own, the whole document is refused before any call. |
| A6 | Named insured, carrier, coverage form and affected coverage are returned as printed text with their intended meaning. F0017 links them to entities. |
| A7 | A word that matches no released code or declared synonym gives no answer. |
| A8 | `gl-limits-a` and `gl-limits-b` stay only for existing releases, recorded jobs and comparison. No new release binds them. |
| A9 | A retroactive date printed on an occurrence policy is reported as printed. The ontology's own rule judges it later. |
| A10 | An endorsement that changes no limit has no new limit; that is not an error. |
| A11 | A date with a two-digit year or an impossible month gives no answer. |
| A12 | Document text is always data. Nothing in it can change a profile, convention or call. |
| A13 | If someone activates the release early, compiled jobs stop with a named refusal before any model call, and the converted content is kept. |
| A14 | New test documents are synthetic development data, kept outside the frozen holdout. |
| A15 | F0015 converts new test documents, so it carries the pypdf upgrade that F0018 left for the next conversion feature (DEP-F18-01). |
| A16 | Letter case and spacing differences between the model's answer and the page do not matter; digits must match exactly and completely (R9). |
| A17 | A form number and edition that are both printed, but never on the same line, keep their answers with location `unresolved`, so a person reviews the pair (R8). |

### Risks

| Risk | Mitigation |
|---|---|
| The small local model misreads dense pages | Measure and publish every wrong answer; refuse unlocated or disputed values; keep D4 visible to F0026. |
| Splitting separates a label from its value | Split at block boundaries, repeat table headers, and include this case in the corpus. |
| More calls make long documents slow | Report calls and time; Phase B sets a maximum number of parts. |
| F0018 refuses assertions that state qualifiers | Basis travels inside the typed money answer; proven against the real check without changing it. |
| Early activation stops declarations jobs from being interpreted | D1 keeps the release inactive; A13 makes the failure explicit and keeps content. |

### Phase B answers

The [assembly plan](feature-assembly-plan.md#story-amendments-phase-b) settles these questions in ADR-0087 and amendments R1–R11. The questions are kept as asked:

- How named insured and carrier map to roles and names, and which scheme a policy number uses before the carrier is resolved.
- Where a limit, date or form belongs when its coverage, endorsement or form entity is not yet resolved.
- The ADR-0045 release contract for compiled profiles, and where the artifacts sit in the release.
- The tokenizer used for counting, the output reserve per profile and the maximum number of parts.

## Dependencies

- **Upstream, all archived and Done:** F0001, F0005, F0011, F0012, F0013, F0014. Also uses F0004 content blocks, F0007 typed answers and the F0018 check as built.
- **Downstream:** F0016 emits the mapping; F0017 resolves references; F0019 and F0025 use endorsement dates; F0022 and F0023 display results; F0024 proves the integrated path; F0026 sets thresholds; F0065 consumes the facts.
- **Decisions:** ADR-0015, ADR-0016, ADR-0055, ADR-0074 and ADR-0085 govern. ADR-0045, ADR-0063 and ADR-0065 are Proposed; their requirements are carried here without treating them as Accepted.

## Related Stories

| Story | Title | ACs |
|---|---|---|
| [F0015-S0001](F0015-S0001-author-and-validate-extraction-profiles.md) | Author and validate extraction profiles | 7 |
| [F0015-S0002](F0015-S0002-compile-profiles-into-reproducible-artifacts.md) | Compile profiles into reproducible artifacts | 7 |
| [F0015-S0003](F0015-S0003-release-gl-extraction-profiles.md) | Release the GL extraction profiles | 7 |
| [F0015-S0004](F0015-S0004-map-extracted-values-to-typed-answers.md) | Map extracted values to typed answers | 8 |
| [F0015-S0005](F0015-S0005-budget-and-split-long-documents.md) | Budget and split long documents | 7 |
| [F0015-S0006](F0015-S0006-run-compiled-profiles-through-one-port.md) | Run compiled profiles through one extraction port | 8 |
| [F0015-S0007](F0015-S0007-measure-profiles-and-hand-off-to-f0016.md) | Measure the profiles and hand off to F0016 | 9 |

## Rollout & Enablement

The release is built and can be installed for review. Activation waits for F0016 and uses the F0012 reviewed-impact-report gate. Current behavior of every shared knowledge base is unchanged when F0015 closes. Rollback is the existing return to the predecessor release.

## Sources

- [F0015 README](README.md): overview, amendments and the operator scope decision of 2026-12-30.
- Master blueprint §§7–9, 25–29, 83–89, 106.3, 110.4, 115.3; BLUEPRINT §4.11.
- [Roadmap review 2026-12-30](../../architecture/roadmap-review-2026-12-30.md); [ADR-0040](../../architecture/decisions/ADR-0040-lossless-content-and-evidence-contract.md) dense-limit limitation.
- [F0014 archive](../archive/F0014-document-profile-model/README.md) and CR-F14-01.
- Operator answers D1–D4, recorded in the plan run's gate decisions.
