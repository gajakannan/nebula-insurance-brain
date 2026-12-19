# F0014-S0005 — Select one released profile before extraction

**Story ID:** F0014-S0005
**Feature:** F0014 — Document Profile model
**Title:** Select one released profile before extraction
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** document intelligence engineer (Mateo)
**I want** Nebula to select exactly one released profile from a document's declared classification before the direct-baseline pipeline runs, and to record that selection as the run's profile identity
**So that** every interpretation run cites one reviewed profile and module set, and an unmatched or ambiguous document is refused instead of interpreted with a default.

## Context & Background

ADR-0014 makes interpretation scope depend on document type plus business context; the README requires Nebula to select the released profile before the direct-baseline pipeline executes (ADR-0055, ADR-0074) and to pass the selected profile and version to F0015 and F0016. Master blueprint §28 lists `document_profile_id` on every run. Today the job payload carries a hand-typed profile pair. PM assumptions A1 and A6 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** Given a document whose current classification matches exactly one profile in the active release, when its interpretation job is submitted, then the trusted submitter records one selection (profile ID, version, digest, release reference, classification assertion used, resolved module list, time) and the worker verifies it at lease before any extraction step runs (R1).
- [ ] **AC2:** Given a casualty loss run declared with line of business workers compensation, the resolved module list is the loss-run base, the casualty extension and the workers-comp module. A property loss run resolves to the base and the property extension (§7, §83).
- [ ] **AC3:** Given no matching profile, no active release or more than one matching profile, then the submission is rejected and no job is enqueued, with the reason `NO_PROFILE`, `NO_ACTIVE_RELEASE` or `AMBIGUOUS_PROFILE` respectively (R2; `EXTRACTION_PROFILE_UNBOUND` is retired by D7, see AC8). The rejection is recorded in the job's audit trail, no run or assertion is written and no default profile is used (A1).
- [ ] **AC4:** The run created for the job records its profile selection, its extraction-profile ID and version equal the selection's binding, and the job no longer accepts a caller-supplied profile pair (R3). A mismatch between the selection and the run's profile identity fails the job without publishing results.
- [ ] **AC5:** Selection is deterministic and makes zero model or network calls: the same classification and active release produce the same selection and module list in two runs.
- [ ] **AC6:** A selection is made once per job. Activating or rolling back a release after selection does not change that job's selection or its run (A6); a retry of the same job reuses the recorded selection.
- [ ] **AC7:** A selection is recorded only inside the job's own tenant/knowledge base, and the worker never selects a profile from another tenant's or knowledge base's release.
- [ ] **AC8:** Given a selected profile with no extraction binding (in v0.1 the GL coverage-form, forms-schedule and endorsement profiles and both loss-run profiles), the submission records a `SELECTED` selection with job mode `CONTENT_ONLY` and enqueues a content-only job. At lease the worker verifies the selection, then converts and retains the document version and content artifact through the existing parse-once path under `ingest` authority only. It creates no interpretation run, admits no assertion and makes zero model calls. A re-submission of the same bytes and classification reuses the retained artifact. An extraction binding added by a later release applies only to later submissions (D7).

## Edge Cases & Error Scenarios

A document whose classification was corrected after its job was leased keeps the leased selection; a new job uses the corrected classification. A job leased under a release later rolled back still completes with its recorded selection. A crashed job that resumes reuses its recorded selection, never reselects. A content-only job whose conversion fails is recorded as a failed job with the existing conversion reason; the classification and selection stay recorded and a later submission of the same bytes may retry it. A content-only job never falls back to interpretation, and an interpretation job never degrades to content-only. Legacy runs with free-text profile strings stay readable and unchanged; no backfill.

## Interaction Contract

Entry point: the worker's document job, leased by the existing durable job runtime (ADR-0074) as a `ServicePrincipal`; no human entry point. Refused states: `NO_PROFILE`, `NO_ACTIVE_RELEASE`, `AMBIGUOUS_PROFILE`, cross-tenant/knowledge-base release. Persistence evidence: a fresh read of the job and its run shows the recorded selection and equal run profile identity; for a content-only job, the selection's job mode, the finished job and the retained content artifact, with no run; refusals are recorded on the job.

## Data Requirements

Selection record fields listed in AC1; refusal reason; job and run identity. How the selection is attached to the job lease and the run record is a Phase B decision.

## Role-Based Visibility

Authorization: the worker's `ServicePrincipal` selects for its own jobs only; tenant members read selections through S0007. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic, model-free selection. Selection time measured and recorded per job; no budget invented. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0003 (active release with profiles), S0004 (classification); F0004/F0005 document delivery path; ADR-0074 job controls. Consumed by F0015 (compile) and F0016 (run pinning).

## Out of Scope

Extraction-template compilation and prompts (F0015); run scope recording and interpretation outcomes (F0016); OPEN-route execution (F0066); reinterpretation scheduling.

## Questions & Assumptions

No open business-rule question. Operator decision D7 and PM assumptions A1 and A6 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run (run `2026-12-18-bfac554b`).
- [ ] PostgreSQL proof of selection, each refusal, pinning across activation, retry reuse and tenant isolation.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
