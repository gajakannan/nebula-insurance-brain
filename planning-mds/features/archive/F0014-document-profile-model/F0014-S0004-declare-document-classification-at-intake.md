# F0014-S0004 — Declare document classification at intake

**Story ID:** F0014-S0004
**Feature:** F0014 — Document Profile model
**Title:** Declare document classification at intake
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** document intelligence engineer (Mateo)
**I want** to declare each document's type and business context when I submit it, recorded as an append-only classification assertion
**So that** profile selection keys on an attributable, correctable declaration instead of a free-text profile string or an inferred guess.

## Context & Background

Master blueprint §7 lists the classification keys; the data model reserves `document_classification_assertion` (§78, F0003 reservation). Operator decision D2 (G1, 2026-12-17) makes the classification declared at intake, with basis `DECLARED`, and corrections superseding through F0009 lineage. The README forbids delegating classification authority to upstream graph inference. PM assumptions A2, A3 and A5 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** Given a trusted submission with a declared classification (document type required; line of business, purpose and other declared keys optional), when the submission is accepted, then one classification assertion is recorded for the document version with each declared value, basis `DECLARED`, the declaring principal, the human attribution supplied with the submission and the recorded time.
- [ ] **AC2:** Given a submission without a document type, or a coverage form or endorsement without a form identifier (R4), when it is submitted, then it is rejected with a named reason and no document version, job or classification is written (A2).
- [ ] **AC3:** Given a declared value that is not a term of the active release for that tenant/knowledge base, or a key no released profile declares, when it is submitted, then it is refused with a reason naming the key and value (A3).
- [ ] **AC4:** Given an existing classification, when a correction is declared for the same document version with a governed change reason, then a new assertion supersedes it. The earlier assertion stays readable in history with its superseded-by link, and a correction without a change reason is refused (A5).
- [ ] **AC5:** A correction affects only selections made after it. Existing jobs and runs keep the selection and classification they recorded, and no interpretation or reinterpretation job is enqueued by the correction (A5, scope guard). The correction's transaction recomputes the completeness metadata of every package that contains the corrected document version (S0006 AC8, D5); this reads recorded classifications and assertions only and reinterprets nothing.
- [ ] **AC6:** Only a principal with submission authority in the target tenant/knowledge base can declare or correct. A nonmember or cross-tenant/knowledge-base attempt is refused, writes nothing and reveals nothing about the document's existence.
- [ ] **AC7:** Every accepted declaration and correction writes an audit record with principal, attribution, document version, assertion identity and time; refused attempts write no classification. The declaration path makes zero model calls.

## Edge Cases & Error Scenarios

Re-submitting identical bytes with the same classification is idempotent and records no second assertion. Re-submitting identical bytes with a different classification is a correction and needs a change reason. Two concurrent corrections for one document version serialize; exactly one supersedes the other, and neither is lost. A declared value that becomes non-current after a later release keeps its recorded meaning in history. A correction to a document version that belongs to no package records no completeness result.

## Interaction Contract

Entry point: the trusted document-submission entry point (the worker submission service, invoked by an operator script or CLI as a `ServicePrincipal`), extended to carry a declared classification and, for corrections, a change reason. Allowed: a principal with submission authority in the tenant/knowledge base. Refused: missing document type, unknown term, missing change reason on correction, missing authority. Persistence evidence: a fresh read of the document version returns the current classification and its history; the audit record exists; a package containing the version shows a new completeness result when the correction changed it (D5). No screen and no write route.

## Data Requirements

Document version, declared key/value pairs, basis `DECLARED`, declaring principal, human attribution, recorded time, superseded-by link, change reason. Storage, identifiers and attribution fields are Phase B decisions.

## Role-Based Visibility

Authorization: a `ServicePrincipal` with submission authority declares and corrects for its tenant/knowledge base; tenant members read classifications through S0007. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Append-only history; idempotent resubmission; zero model calls. Declaration latency measured and recorded; no budget invented. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

F0004 document versions and trusted submission; F0009 correction lineage; F0010 governed change reasons; S0003 active release vocabulary; S0006 AC8 package recompute on correction.

## Out of Scope

Any classifier or classification proposal; classification UI; write routes; connectors and non-local intake (F0050); reinterpretation after correction.

## Questions & Assumptions

No open business-rule question. Operator decisions D2 and D5 and PM assumptions A2, A3, A5 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run (run `2026-12-18-bfac554b`).
- [ ] PostgreSQL proof of declaration, refusals, correction history, idempotency and concurrency.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
