# ADR-0085: Released Document Profiles, Declared Classification and Package Completeness

## Status

- [ ] Proposed
- [x] Accepted
- [ ] Superseded
- [ ] Rejected

**Date:** 2026-12-18
**Deciders:** Architect (F0014 plan run `2026-12-17-0595a5ba`; rework run `2026-12-17-7291e063`); operator decisions D1–D4, D3a, D3b at G1 and Phase A approval `approve-phase-a` (2026-12-18); rework decisions D5–D8 and Phase A re-approval `approve-phase-a` (2026-12-18)
**Builds on:** [ADR-0014](ADR-0014-document-profiles-drive-interpretation.md) (Accepted), [ADR-0039](ADR-0039-typed-insurance-values-and-completeness.md) decision 6 (Proposed), [ADR-0045](ADR-0045-ontology-release-compatibility.md) (Proposed), [ADR-0063](ADR-0063-open-statements-and-signature-alignment.md) (accepted as direction), [ADR-0074](ADR-0074-local-document-job-execution-controls.md) (Accepted), [ADR-0081](ADR-0081-foundation-ontology-authoring-and-release-runtime.md) (Proposed; as built by F0012), [ADR-0084](ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md) (Accepted).
**Accepted:** 2026-12-19 by the operator at the F0014 feature-run G4 (`2026-12-18-bfac554b`), after the acceptance proofs below were recorded in that run.
**Plan approval:** Phase B approved 2026-12-18 by operator token `approve-phase-b`; rework (D5–D8, R7–R10) re-approved 2026-12-18 by operator token `approve-phase-b` in run `2026-12-17-7291e063`. Both approve the plan, not formal ADR acceptance.
**Feature:** [F0014](../../features/archive/F0014-document-profile-model/README.md); [assembly plan](../../features/archive/F0014-document-profile-model/feature-assembly-plan.md).

## Context

Interpretation scope depends on document type plus business context (ADR-0014), but the as-built system has no document profile. The trusted submitter (`brain_ingestion.submission.enqueue_document`) takes an operator-typed `--profile` naming a hand-written extraction template (`brain_extraction.profiles.PROFILES`), and the job payload, request key and run copy that free text. F0012 reserved an empty `artifact_slots.profiles` slot in `ontology-release-manifest/v1`; its compiler always writes it empty. F0013 declared the GL expected-forms rule (`insurance.gl.constraint.expected-forms`, stage `consumer-defined`, consumer F0014) but nothing executes it. Only one release is active per tenant/knowledge base (`ontology_release_selection`). The submitter's existing `--classification` flag carries F0002 security labels, not document type.

## Decision

### D1. Profiles are release artifacts

A document profile is an authored file under `profiles/documents/`, validated against a new `document-profile-authoring/v1` schema and normalized with the release's JCS digest rules. A release request (`release.yaml`) gains an optional `profiles:` list. The compiler validates each profile against the composed release and writes `profiles.json` (normalized profiles) beside the existing outputs, filling `artifact_slots.profiles` with `{ref: "<id>@<version>", digest}`; the manifest digest covers it. A request without `profiles:` compiles exactly as today, so `foundation@1` and `insurance-gl@1` stay byte-identical.

Profile kinds are `document` (selected from a classification) and `package` (named when a package is declared). A document profile declares `match` (allowed code values per classification key), `modules.base`, optional `modules.conditional` (key, value, modules), `sections` with `interpretation_route`, and an optional `extraction` binding. A package profile declares `expected_components` and cites the ontology constraint it executes. Modules are named by ID; the release lock supplies exact versions and digests.

Compile rejects, with named codes: an unknown or missing module; a match or conditional value that is not a `code_value` of the key's code list in the release; a key with no code list in the release; two document profiles that overlap (for every key both declare, their allowed sets intersect); a non-`TEMPLATE` section (`ROUTE_NOT_ACTIVATED`, until F0066's parity gate amends the supported-route set); `expected_components` on a document profile; and a profile ID/version whose digest differs from any committed release lock (`PROFILE_VERSION_CONFLICT`).

### D2. One composed release: `insurance-documents@1`

F0014 publishes `ontology/releases/insurance-documents/1/` with predecessor `insurance-gl/1`. It composes the unchanged `foundation@1`, `insurance-core@1` and `general-liability@1`, plus five new vocabulary-only modules: `insurance-documents@1` (`doc`; document-kind and line-of-business code lists), `loss-run@1` (`lr`), `loss-run-property@1` (`lrp`), `loss-run-casualty@1` (`lrc`) and `loss-run-workers-comp@1` (`lrw`). The new modules declare no predicate, constraint or projection. It also carries seven profiles: five GL (four document, one package) and two loss-run. Because a knowledge base has one active release, profiles are selectable only after an `OntologySteward` activates this release through the F0012 impact-report gate. GL predicates resolve unchanged because the release is a superset.

### D3. Declared classification is an append-only record

The trusted submitter declares `document_kind` (required) and optional `line_of_business`, plus `form_identifier`/`form_edition` for coverage forms and endorsements. They are stored in `document_classification` with basis `DECLARED`, the executing principal, an attributed operator principal, the release used to resolve codes, and `recorded_at`. The row is keyed by the minted artifact and document-version IDs, which exist before their records (like `provision_resource_access(allow_before_record=True)`); the importer verifies them against the imported manifest. A correction is a new row that `supersedes` the current one, requires change reason `corrected` (ADR-0083 vocabulary) and a rationale, and is serialized by a unique index on `supersedes`. Rows are never updated or deleted.

### D4. Selection happens once, at submission, and is verified at lease

The submitter selects in the same transaction that records the classification: the active release → the document profiles whose `match` admits the classification → exactly one, or rejection `NO_ACTIVE_RELEASE`, `NO_PROFILE` or `AMBIGUOUS_PROFILE`. A selected profile with an extraction binding gets job mode `INTERPRET`; one without gets `CONTENT_ONLY` (rework D7). The resolved module list is base plus every conditional entry whose key/value equals the classification. A `document_profile_selection` row records outcome, reason, job mode, profile, release, modules, extraction binding and classification used. A rejection writes no job. A selected job's payload carries the job mode, the selection ID and the profile ref and digest, and its request key includes them. A `CONTENT_ONLY` job is authorized for `ingest` only: at lease the worker verifies the selection, converts through the supervised converter and registers the source document, document version and content artifact through the existing publisher. It finishes without an interpretation run, an import or a model call. This is how coverage forms, forms schedules, endorsements and loss runs are retained and become package members before F0015 binds their templates; a later binding applies only to later submissions. At lease, the neuron worker reloads the selection and refuses `queued profile selection changed` on any mismatch before conversion; it never reselects. The engine importer requires the run's extraction profile to equal the selection's binding, and records `document_profile_selection_id` on the run. Legacy runs keep their free-text pair.

### D5. Package completeness is recorded metadata, never a fact

`document_package` (policy identifier as a scoped identifier, term start/end, package profile from the active release) and `document_package_member` are declared through the trusted submitter. A pure evaluator computes `package_completeness_result` rows, which are append-only, sequenced, and written only when the input digest changes. It runs on declaration, on member addition, inside the importer transaction that commits a run for a member artifact, and inside the transaction of an accepted classification correction for any member's document version (rework D5; cause `classification_corrected`). Every recompute first locks the package row, so concurrent writers cannot collide on the result sequence. A package has at least one member, enforced by a deferred constraint trigger, and at most one member currently classified declarations, enforced under the package lock (`PACKAGE_MEMBERS_REQUIRED`, `DECLARATIONS_MEMBER_DUPLICATE`; rework D6, D8). Inputs are current member classifications plus current asserted-mode v2 typed assertions on the member's document version: `ins:coverageTrigger@v1` from members classified declarations, and `ins:formIdentifier@v1` + `ins:formEdition@v1` paired by subject from the forms-schedule member. The coverage trigger is the set of distinct current values. An empty set leaves the coverage form `UNDETERMINED` (`COVERAGE_TRIGGER_UNKNOWN`). More than one value leaves it `UNDETERMINED` (`COVERAGE_TRIGGER_CONFLICT`): no value is chosen and neither form is expected in its place. A schedule counts as processed only when that member's latest run is `COMPLETE` (else `SCHEDULE_NOT_PROCESSED`). A form is received when issuer, normalized number and, when the expected component states one, edition match. State: `INCOMPLETE` if any component is known missing, else `UNDETERMINED` if any is undeterminable, else `COMPLETE`. No FactSlot answer, canonical fact or negative fact is written.

### D6. Read route and authorization reuse content-artifact grants

`GET /content/{artifactId}/profile` returns the artifact's document classification history and selections. `GET /packages/{packageId}` returns the latest completeness result. Both authenticate through `current_principal` and authorize `read` on `content_artifact` through `AuthorizationExecution`. For a package, every member artifact must be allowed; any denial, unknown ID, cross-scope ID or empty member set is the same non-disclosing 404. A shared `require_all` helper denies an empty key list before calling `decide`, which would otherwise return no decision and make "all allowed" vacuously true (rework D8). Mutations reuse the submitter's existing `ingest` decision on each artifact. No role, resource type or grant is added.

## Consequences

- F0015 replaces the `extraction` binding with compiled templates; until then only `gl-declarations@1` (bound to `gl-limits-a@1`) is interpreted, and the other six document profiles retain content through `CONTENT_ONLY` jobs (rework D7).
- F0016 records scope with the selected profile release and produces the schedule runs and assertions that make packages determinable; the importer hook already recomputes them. A content-only forms schedule stays `SCHEDULE_NOT_PROCESSED` until then.
- F0022/F0023 read the new routes; F0066 amends the supported-route set; F0031 edits profiles.
- One migration (0020) adds five tables, one nullable run column and one deferred member-count constraint trigger; `scripts/contracts` publishes three new schemas and the OpenAPI paths.
- The shared document worker gains a second job mode; its implementation needs a reviewer beyond the author and the primary owner's acknowledgment (high KG risk band on `capability:semantic-interpretation-run`).

## Alternatives Considered

- **Select at lease time.** Rejected: the request key and idempotency depend on profile identity at submission, and a lease-time selection could differ between retries after an activation.
- **Separate profile release per line of business.** Rejected: one active release per KB means only one set could be selectable.
- **New `document_package` resource type and grants.** Rejected for v0.1: member artifact grants already express who may see the evidence, and requiring all members avoids leaking a restricted member through a missing-component name.
- **Most-specific-match selection.** Rejected: no product rule defines specificity (PM A1); overlap is rejected at compile time.
- **Keep rejecting unbound profiles (`EXTRACTION_PROFILE_UNBOUND`).** Rejected in the rework: no fresh coverage form, schedule or endorsement could ever be retained, so packages could not be built (plan review ARCH-001).
- **Mark results stale on correction instead of recomputing.** Rejected in the rework (D5): it adds a fourth state that every consumer must handle, while the recompute is deterministic metadata work.
- **Pick one trigger, or require both coverage forms, on conflict.** Rejected (D6): either choice invents an insurance interpretation; `UNDETERMINED` reports the conflict without asserting anything.
- **Anchor empty packages on a tenant/KB-scope decision.** Rejected (D8): it needs a new decision path, and a package with no member has no evidence to report.

## Acceptance (separate from Phase B approval)

Accepted 2026-12-19. The F0014 feature run `2026-12-18-bfac554b` recorded every condition below (case receipt, engine/neuron PostgreSQL suites, route isolation), and the operator accepted the ADR at G4. Conditions (historical): byte-identical recompilation of all three releases; each compile rejection; PostgreSQL proof of declaration, correction, selection outcomes including content-only retention with no run and zero model calls, pinning across activation, importer equality, completeness states (EX-OWN-002) built from fresh submissions, correction recompute, trigger conflict, declarations and empty-package refusals, and route isolation including the empty member set; and operator acceptance.

## References

- Master blueprint §§7, 8, 28, 83, 107.4, 112; [F0014 PRD](../../features/archive/F0014-document-profile-model/PRD.md); [EX-OWN-002](../../examples/source-authority-and-information-state.md#ex-own-002--listed-endorsement-not-supplied); [F0013 expected-forms rule](../../features/archive/F0013-insurance-core-gl-ontology/F0013-S0005-declare-gl-completeness-and-expected-forms.md).
