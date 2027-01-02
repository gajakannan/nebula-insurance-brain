# F0015-S0007 — Measure the profiles and hand off to F0016

**Story ID:** F0015-S0007
**Feature:** F0015 — Extraction Profile compiler
**Title:** Measure the profiles and hand off to F0016
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Not Started

## User Story

**As a** document intelligence engineer (Mateo)
**I want** the released profiles run on the live local model over synthetic documents with independently written expected answers, and a reproducible record of what they got right and wrong
**So that** F0016, F0024 and F0026 start from measured behavior, and nobody mistakes a passing build for an accurate one.

## Context & Background

The F0005 corpus holds thirteen synthetic declarations documents with expected values for five fields. It has no endorsement or stand-alone forms-schedule documents. F0005 asked that later qualification commit the corpus with its generation command and keep predicted values. The operator chose to measure and report without an accuracy gate (D4); F0026 owns release thresholds. PM assumptions A14 and A15 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** A synthetic corpus covers every v0.1 field of all three document types. It includes native and scanned pages, a document long enough to split, parts that disagree, a claims-made policy, an unstated deductible basis, an unrecognized value and an embedded instruction. The generation command is committed and rebuilds the same bytes.
- [ ] **AC2:** Expected answers are written independently of the compiler and its output, and the corpus is labeled synthetic development data, outside the frozen holdout.
- [ ] **AC3:** One live run on the local model reports, for each field: right, wrong, not stated, refused by reason, and not processed, plus evidence precision. Every wrong typed answer is listed with its expected and predicted value.
- [ ] **AC4:** The report states that no accuracy threshold was applied (D4) and compares the each-occurrence and general-aggregate fields with `gl-limits-a` on the same documents, for information only.
- [ ] **AC5:** A refused or unlocated value is never counted as right, and no refusal is reported as a typed answer. The run fails if either happens.
- [ ] **AC6:** The report records profile, schema, prompt, mapping, configuration and model identities, token counts, call counts and time per document, so the run can be repeated. Predicted values are kept.
- [ ] **AC7:** Worked examples with stable IDs cover the field mapping, US conventions, composition, splitting with disagreement and unresolved references. Each has a definition, a worked case and a boundary case, and runs from one documented command.
- [ ] **AC8:** A handoff note lists for F0016 every outcome type, refusal reason and field mapping it must store, and for F0017 each reference that needs resolution.
- [ ] **AC9:** Before any corpus document is converted, the converter environment uses pypdf 7.2.0 or later (F0018 follow-up DEP-F18-01), the existing conversion tests pass on it, and the dependency scan result is recorded (A15). The upgrade waits until no queued document still needs its first conversion. The step also lists documents whose earlier jobs ended without content, because they cannot be resubmitted after the upgrade (R11).

## Edge Cases & Error Scenarios

If the live model is unavailable, the measurement is reported as not run; recorded responses never stand in for it. A document that fails is counted as not processed, not dropped from the totals.

## Interaction Contract

Entry point: one documented measurement command and one example command. They write only run evidence, never assertions, facts or reviews. N/A audit event: no product data changes.

## Data Requirements

Corpus manifest with digests, expected answers, predicted answers, per-field counts, run identities, token and time measurements, example records.

## Role-Based Visibility

Authorization: a contributor runs the commands locally on synthetic data. No tenant data is read. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Measurements are reported as observed, and no target is invented. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0001 to S0006; the local model service; F0005 corpus and method. Consumed by F0016, F0017, F0024 and F0026.

## Out of Scope

An accuracy threshold; prompt tuning against the holdout; licensed or real customer documents; the integrated real-model proof (F0024).

## Questions & Assumptions

No open business-rule question. Operator decisions D1–D4 and the PM assumptions cited above are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [ ] Every AC above has a concrete observed proof in the later feature run.
- [ ] Rebuilt corpus, one live measurement report and example reproduction.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
