# ADR-0087: Compiled Extraction Profiles and the Released Field Mapping

## Status

- [x] Proposed
- [ ] Accepted
- [ ] Superseded
- [ ] Rejected

**Date:** 2027-01-01
**Deciders:** Architect (F0015 plan run `2027-01-01-ddbed5f3`); operator decisions D1–D4 and Phase A approval `approve-phase-a`
**Plan approval:** first version approved in run `2027-01-01-ddbed5f3`; rework approved by operator token `approve-phase-b` in run `2027-01-01-7e900ab2`. Plan approval is not formal ADR acceptance.
**Builds on:** [ADR-0015](ADR-0015-extraction-profiles-are-composable.md), [ADR-0016](ADR-0016-semantic-reinterpretation-is-incremental.md), [ADR-0055](ADR-0055-local-inference-profile-phi-4-mini-on-vllm.md), [ADR-0074](ADR-0074-local-document-job-execution-controls.md), [ADR-0084](ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md), [ADR-0085](ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md), [ADR-0086](ADR-0086-authorized-canonical-orchestration-and-runtime-isolation.md); [ADR-0045](ADR-0045-ontology-release-compatibility.md), [ADR-0063](ADR-0063-open-statements-and-signature-alignment.md) and [ADR-0065](ADR-0065-assertion-admission-text-origin-and-mood.md) (Proposed).
**Feature:** [F0015](../../features/F0015-extraction-profile-compiler/README.md); [assembly plan](../../features/F0015-extraction-profile-compiler/feature-assembly-plan.md).

## Context

An extraction template is a Python class. Its fields have no ontology meaning, so the F0018 source check refuses every extracted value: it compares an assertion's predicate key and canonical answer with the slot, and refuses assertions that carry qualifiers. One model call reads the whole document, and an oversized document is refused. The prompt is built from Docling text items only, so text in table cells never reaches the model. The release manifest reserves `templates` and `compiler` slots that nothing fills.

## Decision

### D1. Extraction profiles are release artifacts

Profiles are authored as data under `profiles/extraction/`, validated against `extraction-profile-authoring/v1`, and compiled with the ontology release that names them. A release request gains an optional `extraction_profiles:` list. The compiler writes `extraction-profiles.json` beside `profiles.json`, fills `artifact_slots.templates` with `{ref, digest}`, fills `artifact_slots.compiler` with the compiler contract identity, and adds an optional `extraction_profiles_digest` to the manifest. A request without the list compiles to the same bytes as before.

Each compiled row holds the JSON Schema, prompt, field mapping and pipeline configuration with one digest each, and a release context: term digest, modules, constraint execution entries, and the projection-mapping version, digest and omissions. The release context excludes the release reference itself, because the release digest covers the row. The manifest and installed row supply that reference.

A document profile's `extraction` binding gains an optional `artifact_sha256`. It is required when `profile_ref` names a compiled profile, and absent for `gl-limits-a@1`.

### D2. One new composed release

`insurance-documents@2` has predecessor `insurance-documents@1`, the same modules, and new versions of the three bound GL document profiles. It is installable and is not activated by F0015 (operator D1).

### D3. The mapping is released data, and runs as a pure function

Every field has exactly one mapping: an answer (predicate, document-local subject, basis), a role, a reference, or a declared omission. The function returns `ANSWER`, `NOT_STATED`, `REFUSED` with a reason, or `NOT_PROCESSED`.

- An answer is a `fact-answer/v1` envelope, the form F0018 already reads. The limit basis is inside the money value. No qualifier is emitted, so F0018 is unchanged.
- Named insured and issuing carrier map to role assignments (`first-named-insured`, `issuing-carrier`) scoped to the policy term. The party stays printed text with `REFERENCE_UNRESOLVED`. No legal or trade name kind is claimed, because the page does not state one.
- A policy number's scheme is its issuing carrier, so it is `IDENTIFIER_SCHEME_UNRESOLVED` until the carrier is resolved.
- A form number matching the profile's released ISO pattern (`CG nn nn`) gets scheme `iso`, the scheme that the F0014 package profile already expects. Any other form number is `IDENTIFIER_SCHEME_UNRESOLVED`.
- There is no released predicate from an endorsement to its own form. The mapping declares that omission.

### D4. Complete reading under the existing budget

A planner turns content into units: text items and table rows, in reading order. It fills parts using the pinned serving tokenizer and computes the whole plan before the first call. Limits are the ADR-0074 limits, unchanged: 4,096 context, 512 output, 16 calls, 32,768 reserved tokens and 300 seconds per run. A plan that cannot fit is refused with zero calls. Equal answers from several parts merge; different answers give `PARTS_DISAGREE`.

### D5. Evidence is located by the server

Values are searched only in the text sent in that call. A value with no occurrence has no answer (`VALUE_UNLOCATED`). Matching ignores case and spacing but never matches part of a longer number or word. When there are several occurrences, the nearest preceding label on the line may select one; otherwise the answer is kept with precision `unresolved`, which existing rules already send to review. A repeated group is located as a row: returned rows take printed rows in order, and rows are never merged because their location is unknown.

### D6. One port; delivery is closed until F0016

`ExtractionBackend` takes content units, a compiled profile and limits. `direct-baseline` is the only production backend. Interpretation identity covers the artifact digests, model identity, limits and backend identity. The worker refuses a compiled job with `compiled_output_unsupported`, after content is published and before any model call, until F0016 supplies a delivery component. This is not a configuration switch.

A compiled run produces one `extraction-outcome/v1` document holding its identity, call plan, calls, field outcomes and evidence. `InterpretationResult` is unchanged. The run ID depends only on the job and the interpretation identity. The delivery component stores an outcome whole and once, and the job completes after that, so a retry never repeats a delivered run.

## ADR-0045 share settled here

For compiled profiles: identity and version lock, template and compiler slots, release context, and an impact report that compares extraction profiles, fields, mappings and conventions. Stored assessments (F0065) and graph projections (F0034) remain unexamined populations. ADR-0045 stays Proposed.

## Consequences

- Migration 0023 adds the append-only `extraction_profile` table with forced row security, and two terminal job reasons. Only the installer and worker logins can read it. Code and database must move to 0023 together, because startup checks the revision.
- F0016 must store outcomes, partial results and refusal reasons, and then activate the release. F0017 must resolve parties, forms, coverages and the policy-number scheme.
- A carrier form numbered like an ISO form (`CG nn nn`) would be given the ISO scheme. The convention is versioned in the profile and recorded with each answer.
- Values printed several times may need review because their location is ambiguous.

## Alternatives rejected

| Alternative | Why not |
|---|---|
| Emit the basis as an assertion qualifier | F0018 refuses it, and changing that check is out of bounds |
| Generate Python or Pydantic source | Executable artifacts in a release; JSON Schema is enough for the client and validator |
| Load artifacts from files at runtime | The worker would read content that installation never verified or scoped to a tenant |
| Let the first part win, or ask the model to settle | A guess presented as an answer |
| Raise the call or token limits | Changes accepted ADR-0074 controls without a measurement |

## Acceptance evidence required

Byte-identical compile of every release; PostgreSQL installation and tenant-isolation proof; accept and refuse proofs on the unchanged F0018 check; planner completeness and disagreement proofs including tables; zero-reconversion and digest-mismatch proofs; the early-activation refusal; and one live measurement report.
