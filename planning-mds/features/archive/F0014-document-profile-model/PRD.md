# F0014 — Document Profile model

**Feature ID:** F0014
**Feature Name:** Document Profile model
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Phase A approved 2026-12-18 by operator token `approve-phase-a` (plan run `2026-12-17-0595a5ba`); Phase B approved 2026-12-18 by operator token `approve-phase-b` ([assembly plan](feature-assembly-plan.md), proposed [ADR-0085](../../../architecture/decisions/ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md); story amendments R1–R6)
**Plan Run:** `2026-12-17-0595a5ba` (A+B, new); rework `2026-12-17-7291e063` (A+B, existing) after plan review `2026-12-17-dc5ddcff` — operator decisions D5–D8, 57 ACs; Phase A re-approved 2026-12-18 by operator token `approve-phase-a`; Phase B re-approved 2026-12-18 by operator token `approve-phase-b` (reconciliation R7–R10)

## Feature Statement

**As a** document intelligence engineer and domain steward
**I want** versioned document profiles, released with an exact ontology release, that Nebula selects from a declared document classification before extraction runs, and that declare which components a policy package must contain
**So that** every interpretation run uses one reviewed set of ontology modules and sections, and a package missing a scheduled form is reported as incomplete instead of being read as "the form does not exist".

## Business Objective

- **Goal:** deliver the document-profile model of master blueprint §§7, 8, 83 and the package-completeness half of §107.4 under [ADR-0014](../../../architecture/decisions/ADR-0014-document-profiles-drive-interpretation.md) and [ADR-0039](../../../architecture/decisions/ADR-0039-typed-insurance-values-and-completeness.md) rule 6, so that F0015 compiles extraction profiles from a released profile, F0016 pins every run to one, and F0022/F0023 can show an incomplete package.
- **Baseline:** no document profile exists. A document job carries a hand-typed `profile_id`/`profile_version` pair in its payload, and the interpretation run copies it as free text. The `ontology-release-manifest/v1` schema reserves an empty `profiles` slot (F0012). F0013 declared the GL expected-forms rule for a "F0014 package completeness" consumer, but nothing executes it. No loss-run vocabulary exists; insurance-core declares `Claim` and `Loss` as vocabulary only.
- **Target:** all 57 ACs across eight stories have observed evidence in the later feature run. Zero interpretation jobs start without a selected released profile; zero runs whose profile identity differs from the selection; zero negative facts created from a missing package component; zero ambiguous or default profile selections.

## Problem Statement

Interpretation scope depends on document type and business context (ADR-0014), but Nebula has no record of either. A GL declarations page and a casualty loss run would today be interpreted with whatever profile string the submitter typed, against no particular ontology release. F0015 cannot compile a profile that does not exist; F0016 cannot record which profile release scoped a `NOT_FOUND`; F0023 cannot show that an exclusion endorsement listed in the forms schedule was never supplied (EX-OWN-002). Master blueprint §7 and §83 show the profile shape only as sketches, and the loss-run examples there name ontology modules that do not exist.

## Scope & Boundaries

**In Scope (MVP):**

1. A document-profile authoring contract: stable profile ID and immutable version; classification match keys (document type required; line of business, purpose and the other §7 keys optional); base modules; conditional modules keyed on a declared classification value (§83); sections, each declaring `interpretation_route` (ADR-0063); and, for package profiles, expected package components (ADR-0039 rule 6). Validation refuses malformed profiles with named reasons. Only the `TEMPLATE` route can be released in v0.1 (operator decisions D1, D3).
2. Vocabulary-only loss-run ontology modules (operator decisions D3a, D3b): a loss-run base, a property extension, a casualty extension and a workers-comp conditional module, authored on the F0012 path and specializing the insurance-core `Claim` and `Loss` classes. No predicates, constraints or projections.
3. Released profiles: GL policy-package profiles (declarations, coverage form, forms schedule, endorsement) and loss-run profiles (property; casualty with a workers-comp conditional module), digest-pinned in the `profiles` slot of a composed ontology release and activated only through the F0012 reviewed-impact-report gate.
4. Declared classification at intake (operator decision D2): the submitting principal declares the classification with each document. It is recorded as an append-only classification assertion with basis `DECLARED`, the declaring principal and recorded time. A correction supersedes it and never deletes it.
5. Deterministic profile selection before extraction: exactly one released profile from the active release, or an explicit refusal. The selection (profile, version, digest, release, resolved module set, classification used, job mode) is recorded and becomes the run's profile identity, replacing the hand-typed payload pair. A selected profile without an extraction binding enqueues a content-only job that retains the document's content and creates no run (operator decision D7).
6. Package completeness (operator decisions D4–D8): a submitter-declared package of one or more document versions for one policy term, with at most one declarations member. Expected components come from the package profile plus every form its forms schedule lists; received components come from each member's declared classification. The result is `COMPLETE`, `INCOMPLETE` (missing components named) or `UNDETERMINED`, with processing completeness and source freshness. It is recomputed when a member's classification is corrected, and it never creates a negative fact.
7. One read-only HTTP route group (operator decision D1): a document's current classification and recorded selections, and a package's completeness result, under existing tenant/knowledge-base read authority, with no existence leak.
8. Reproducible proof: EX-OWN-002, the §7 property-versus-casualty composition, the §83 workers-comp conditional module, the refusal cases and byte-identical release recompilation.

**Out of Scope:**

- Extraction-profile and template compilation, prompts, token budgets (F0015).
- Interpretation run lifecycle, scope recording, time mentions, and producing forms-schedule entries from documents (F0016).
- Any model, heuristic or rule-based document classifier; classification proposals (operator decision D2).
- The `OPEN` and `TEMPLATE_AND_OPEN` routes at runtime and signature alignment (F0066, v0.2B). The values are storable; a v0.1 release refuses them.
- Loss-run extraction predicates, constraints, projections and claims semantics; any non-GL coverage vocabulary.
- Document 360 and Entity 360 display of selections and incomplete packages (F0022, F0023); profile editing workbench (F0031).
- Tenant-specific profile extensions and a domain-pack manifest (master blueprint §112; later).
- Automatic reinterpretation after a classification correction or a new release (fingerprint-driven scheduling, v0.2+ scope guard).
- Write routes, UI screens, connectors and non-local intake (F0050).

## Personas

See [personas.md](personas.md). Mateo (Document Intelligence Engineer) declares classifications and packages at intake and relies on the selection; Sameer (Domain Steward) authors and approves profiles and loss-run vocabulary and activates the release; Rosa (Business Reviewer) reads a package's completeness through the route; Priya (GL Underwriter) benefits when an answer reports an incomplete package instead of an absent exclusion; Noor (Security Administrator) needs the route to reveal nothing outside the caller's scope. These reuse existing personas and create no runtime role.

## Acceptance Criteria Overview

- A profile validates only with a document type, resolvable modules, a route on every section and no overlapping match keys; v0.1 releases only `TEMPLATE` sections.
- Loss-run base, property, casualty and workers-comp modules declare vocabulary only and specialize, never duplicate, insurance-core `Claim` and `Loss`.
- Every released profile is digest-pinned to one composed release that contains every module it names; recompilation is byte-identical; only an `OntologySteward` activates it.
- Every intake carries a declared classification recorded as an append-only assertion; codes resolve to the active release; a correction supersedes without deleting and without rerunning anything.
- Selection returns exactly one released profile and its resolved module set, or a named refusal; it calls no model and is recorded as the run's profile identity. A profile without an extraction binding retains the document by a content-only job with no run.
- A declared package has at least one member and at most one declarations member, reports `COMPLETE`, `INCOMPLETE` or `UNDETERMINED` with named components, processing completeness and freshness, stays current after a classification correction, never resolves a conflicting coverage trigger by choice, and never creates a negative fact.
- The read route returns classification, selections and completeness only inside the caller's tenant/knowledge base, with ProblemDetails errors and no existence leak.
- EX-OWN-002, §7, §83 and the refusal cases have observed proof on PostgreSQL.

The [acceptance checklist](acceptance-criteria-checklist.md) indexes every AC and its required later evidence.

## UX / Screens

No new or materially changed screen (operator decision D1). Authoring and release use the F0012 command-line and service entry points; classification and package declaration use the trusted document-submission entry point; selection runs inside the worker; the read route is an API surface for later screens (Document 360, F0022; Entity 360, F0023). Each mutation story names its entry point, authority, refused states, recorded result and fresh-read proof.

## Screen Layouts (ASCII)

No UI — this feature adds authored profile files, a release artifact, intake declarations, an in-worker selection step and a read-only API route. No screen, zone or user editing flow is introduced, so Desktop/narrow layouts do not apply. F0022 and F0023 own the screens that will display these results.

## Data Requirements

- **Profile:** stable profile ID, immutable integer version, content digest, classification match keys, base modules, conditional modules per classification value, sections with `interpretation_route`, expected package components (package profiles only), a reference slot for the F0015 extraction profile, and the composed release it is pinned to.
- **Loss-run vocabulary:** module IDs, classes and definitions for the §8 base (identity, financials, status), property extension (location, cause of loss, property damage, CAT event, business interruption, contents), casualty extension (claimant, injury, attorney, litigation, medical, indemnity) and workers-comp conditional module; exact module dependencies.
- **Classification assertion:** document version, declared values per match key, basis `DECLARED`, declaring principal, human attribution where the submitter acts for an operator, recorded time, superseded-by link and change reason for corrections.
- **Selection record:** job and run identity, selected profile ID, version, digest, release reference, resolved module list, classification assertion used, job mode (interpret or content-only), outcome or refusal reason, recorded time.
- **Package:** tenant/knowledge base, policy identity (scoped policy number and policy term), member document versions (at least one; at most one declarations member; never removed), package profile; completeness result with expected, received, missing and undetermined components (each undetermined component with a reason), the cause of the recompute, processing completeness per member, source freshness (latest member receipt time) and recorded time.
- **Read route payloads:** published through the F0011 offline contract bundle and OpenAPI; errors as ProblemDetails.

Physical tables, identifiers, code vocabularies for document types and lines of business, payload shapes and route paths are Phase B decisions.

## Role-Based Access

| Principal / existing role | Validate / compile profiles (offline) | Install release / review impact / activate / roll back | Declare or correct classification; declare package | Run selection | Read route |
|---|---|---|---|---|---|
| Operator at the command line (no runtime principal) | Yes — files only; no database effect | Only when acting as a principal holding the existing grants | Only through the trusted submission entry point as a principal with submission authority | No | No |
| ServicePrincipal | No new authority | Existing `install` grant only; never activates | Yes, through the trusted submission entry point in its tenant/knowledge base (Phase B confirms the grant) | Yes, inside the worker for its own jobs | No |
| OntologySteward | No new authority | Existing `review`, `activate` and roll-back grants | No | No | Existing scoped read |
| TenantMember / Reviewer | No | No | No | No | Yes, in a tenant/knowledge base where the principal has current membership |
| Unverified, nonmember, cross-tenant or cross-KB caller | No | No | No | No | No; the response is indistinguishable from "not found" |

F0014 adds no role and no business authority. Whether the read route needs a new resource type or reuses the existing content read grant is a Phase B decision; either way no principal gains access it does not already hold for the documents involved.

## Success Criteria

All 57 ACs pass with later observed evidence. Byte-identical recompilation of the composed release including profiles; 100% of interpretation jobs in the proof suite carry a recorded selection equal to their run's profile identity; zero `COMPLETE` results while a schedule is unprocessed, while the coverage trigger conflicts, or after a correction that removed a received component; zero negative facts from missing components; zero packages without a member; zero route responses that reveal another tenant's or knowledge base's documents. PostgreSQL proves intake, selection, completeness and the route. At least 80% changed executable-code coverage. No latency budget is invented; selection and completeness times are measured and recorded.

## Risks & Assumptions

**Operator decisions at G1 (2026-12-17),** recorded in the run's [gate decisions](../../../operations/evidence/runs/2026-12-17-0595a5ba/gate-decisions.md):

- **D1 delivery depth:** runtime selection, database records and a read-only HTTP route; no UI.
- **D2 classification authority:** declared at intake by the submitting principal; recorded with basis `DECLARED`; corrections supersede through F0009 lineage; no classifier.
- **D3 profile set:** GL policy-package profiles on the `TEMPLATE` route, plus loss-run profiles.
- **D3a loss-run modules:** F0014 authors them as declared vocabulary only and installs them in a composed release.
- **D3b loss-run lines:** property, casualty and workers compensation (base, two extensions, one conditional module).
- **D4 package completeness:** declared package for one policy term; expected = profile components plus scheduled forms; `UNDETERMINED` until schedule entries exist; missing → `INCOMPLETE`, never a negative fact.

**Operator decisions at G1 of rework run `2026-12-17-7291e063` (2026-12-17),** answering plan review `2026-12-17-dc5ddcff` findings PM-01, PM-02, ARCH-001 and ARCH-002; recorded in that run's [gate decisions](../../../operations/evidence/runs/2026-12-17-7291e063/gate-decisions.md):

- **D5 correction freshness (PM-01):** an accepted classification correction recomputes, in its own transaction, the completeness of every package that contains the corrected document version. The recompute is metadata only: digest-gated, append-only, no interpretation job, and existing runs keep their selections.
- **D6 declarations cardinality and trigger conflict (PM-02):** a package has at most one declarations member; a second is refused `DECLARATIONS_MEMBER_DUPLICATE`. When the current asserted coverage-trigger values across the declarations members contain more than one distinct value, the coverage-form component is `UNDETERMINED` with reason `COVERAGE_TRIGGER_CONFLICT`. Nebula never chooses a value and never requires both forms.
- **D7 members without an extraction binding (ARCH-001):** selecting a profile whose extraction binding is null enqueues a content-only job. The job converts and retains the document version and content artifact through the parse-once path, creates no interpretation run and makes zero model calls. `EXTRACTION_PROFILE_UNBOUND` is retired. Coverage forms, forms schedules, endorsements and loss runs can therefore be submitted fresh and become package members; their processing reads `NOT_INTERPRETED`.
- **D8 empty packages (ARCH-002):** a package declaration needs at least one member (`PACKAGE_MEMBERS_REQUIRED`). Members are never removed, so package authority is always decided on at least one member artifact, and the read route fails closed on an empty member set.

**PM assumptions for G3 review:**

- **A1 — one match, no fallback:** selection succeeds only when exactly one profile in the active release matches the declared classification. No default, "generic" or most-specific-wins rule. Release validation refuses two profiles whose match keys can match the same classification, so ambiguity is caught before activation; a runtime ambiguity is still refused.
- **A2 — classification is required at intake:** a document submitted without a declared classification is refused with a named reason and nothing is enqueued. Parse-once behavior is unchanged for documents that are accepted.
- **A3 — codes are release vocabulary:** document types, lines of business and other match-key values are terms of the active composed release, not free strings. Missing document-type terms (declarations, coverage form, forms schedule, endorsement, loss run) are added as vocabulary in Phase B; the Architect chooses the module.
- **A4 — routes in v0.1:** a profile section may store any of `TEMPLATE`, `OPEN`, `TEMPLATE_AND_OPEN`, but a v0.1 release refuses any non-`TEMPLATE` section, naming F0066's parity gate (ADR-0063, BLUEPRINT §4.11 scope guard).
- **A5 — corrections:** a correction is a new declaration for the same document version, through the same entry point, with a governed change reason (F0010) and the human operator's attribution (F0009). It supersedes the earlier assertion, keeps it in history and affects only future selections; existing runs keep their selection. No reinterpretation is scheduled. Package completeness is recomputed from the corrected classification (D5); that recompute is metadata, not reinterpretation.
- **A6 — selection is pinned:** a job's selection is made once, before extraction, from the release active at that moment. A later activation or rollback does not change an in-flight or finished job's selection. Rollback stops future selection of the rolled-back release's profiles.
- **A7 — completeness composition:** `INCOMPLETE` when any expected component is known missing; otherwise `UNDETERMINED` when any expected component cannot yet be determined (forms schedule not processed, coverage trigger unknown so the coverage form is undetermined per F0013, or coverage trigger conflicting per D6); otherwise `COMPLETE`. A package without a forms-schedule member expects only its declarations and trigger-matched coverage form, per the F0013 rule.
- **A8 — received components:** a member counts as received for a component when its declared classification names that component's document type and, for forms and endorsements, the same scoped form identifier (issuer, form number, edition). Matching by content is out of scope.
- **A9 — schedule entries:** in v0.1 the forms-schedule list is read from admitted assertions on the forms-schedule member. Until F0016 produces them, proofs seed them through the existing assertion admission path; no schedule is parsed or inferred by F0014.
- **A10 — completeness is not a fact:** completeness results are recorded package metadata, versioned in recorded time. They are never FactSlot answers, never canonical facts and never negative coverage facts.
- **A11 — loss runs have no package expectations:** loss-run profiles declare no expected package components in v0.1, and a loss run is never a member that completes a GL package.
- **A12 — workers-comp vocabulary:** the workers-comp conditional module declares a workers-comp claim class and only the further terms the Domain Steward can source and define. No term is invented to fill the module.
- **A13 — read authority:** v0.1 read authority is tenant/knowledge-base scope. When a later feature adds per-document restrictions (F0018/F0026), the route must not name a missing component derived from a document the caller cannot read (EX-OWN-002 boundary); F0014 records the rule and proves the in-scope and out-of-scope cases it can construct.
- ADR-0039 and ADR-0045 remain Proposed. This feature supplies ADR-0039 decision 6 profile evidence; acceptance is a separate operator decision.

**Risks:** the composed-release layout (one release with GL and loss-run modules, or separate releases) changes what "active release" means for selection; the Architect settles it in Phase B. The read route is the first HTTP surface over documents beyond content reads and needs a Phase B authorization decision.

## Dependencies

Direct: [F0004](../../F0004-content-artifact-model/README.md) (content artifacts and document versions, Done), [F0012](../../F0012-foundation-ontology/README.md) (authoring and release runtime, Done) and [F0013](../../F0013-insurance-core-gl-ontology/README.md) (insurance-core and GL modules and the expected-forms rule, Done). Kernel carry-ins: F0002 authority and audit, F0006 assertion admission, F0009 correction lineage, F0010 governed change reasons, F0011 offline contracts, F0021 session-authenticated API. Dependency evidence references and audit-pending notes are in the run's [artifact trace](../../../operations/evidence/runs/2026-12-17-0595a5ba/artifact-trace.md). Downstream consumers F0015, F0016, F0022, F0023, F0024, F0031 and F0066 are not prerequisites.

## Related Stories

| Story | Outcome | ACs |
|---|---|---|
| [F0014-S0001](F0014-S0001-author-and-validate-document-profiles.md) | Author and validate document profiles | 7 |
| [F0014-S0002](F0014-S0002-author-vocabulary-only-loss-run-modules.md) | Author vocabulary-only loss-run modules | 6 |
| [F0014-S0003](F0014-S0003-release-profiles-with-an-exact-ontology-release.md) | Release profiles with an exact ontology release | 7 |
| [F0014-S0004](F0014-S0004-declare-document-classification-at-intake.md) | Declare document classification at intake | 7 |
| [F0014-S0005](F0014-S0005-select-one-released-profile-before-extraction.md) | Select one released profile before extraction | 8 |
| [F0014-S0006](F0014-S0006-record-expected-versus-received-package-components.md) | Record expected versus received package components | 11 |
| [F0014-S0007](F0014-S0007-read-profile-selection-and-package-completeness.md) | Read profile selection and package completeness | 6 |
| [F0014-S0008](F0014-S0008-prove-profile-cases-and-reproducible-delivery.md) | Prove profile cases and reproducible delivery | 5 |

## Rollout & Enablement

No implementation or rollout is authorized by this planning checkpoint. After Phase A approval the Architect authors the assembly plan, profile and loss-run module designs, any ADR and the KG bindings. A separate plan-review precedes the feature action, which supplies runtime evidence, signoffs and completion approval.

## Sources

[BLUEPRINT](../../../BLUEPRINT.md) §§0–4.11; [master blueprint](../../../architecture/master-blueprint.md) §§7, 8, 28, 83, 106.3, 107.4, 112; the dated amendments in [README](README.md); [ADR-0014](../../../architecture/decisions/ADR-0014-document-profiles-drive-interpretation.md), [ADR-0039](../../../architecture/decisions/ADR-0039-typed-insurance-values-and-completeness.md), [ADR-0045](../../../architecture/decisions/ADR-0045-ontology-release-compatibility.md), [ADR-0055](../../../architecture/decisions/ADR-0055-local-inference-profile-phi-4-mini-on-vllm.md), [ADR-0063](../../../architecture/decisions/ADR-0063-open-statements-and-signature-alignment.md), [ADR-0074](../../../architecture/decisions/ADR-0074-local-document-job-execution-controls.md), [ADR-0081](../../../architecture/decisions/ADR-0081-foundation-ontology-authoring-and-release-runtime.md), [ADR-0084](../../../architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md); [F0013 expected-forms rule](../../F0013-insurance-core-gl-ontology/F0013-S0005-declare-gl-completeness-and-expected-forms.md); [EX-OWN-002](../../../examples/source-authority-and-information-state.md#ex-own-002--listed-endorsement-not-supplied); [glossary](../../../domain/glossary.md). No external insurance or regulatory authority is asserted; ISO form numbers are cited as identifiers only.
