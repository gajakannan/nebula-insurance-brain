# F0015-S0002 — Compile profiles into reproducible artifacts

**Story ID:** F0015-S0002
**Feature:** F0015 — Extraction Profile compiler
**Title:** Compile profiles into reproducible artifacts
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Not Started

## User Story

**As a** domain steward (Sameer)
**I want** the compiler to turn one composed profile into a JSON Schema, a prompt, a field-to-predicate mapping and a pipeline configuration, each with its own digest
**So that** any extracted value can be traced to the exact instructions and meaning that produced it, and a rebuild proves nothing changed.

## Context & Background

ADR-0015 composes a shared base with line-of-business extensions, and the README requires schema, template, prompt and pipeline configuration to be versioned and hashed. Packaged artifacts must keep the release reference to the predicate-to-projection mapping, its digest and declared omissions; graph writing stays with the projection consumer. PM assumptions A1 and A6 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** Compiling the same sources twice, and on two machines, produces byte-identical artifacts and the same digests for schema, prompt, mapping and pipeline configuration.
- [ ] **AC2:** Composition is proven on one shared policy-document base: policy number and issuing carrier are declared once there, and a GL declarations extension and a GL endorsement extension each add their own fields. The forms schedule compiles from its own base, because the v0.1 field list gives it no shared field.
- [ ] **AC3:** The compiled JSON Schema admits every field of the v0.1 list, including a repeated row for each listed form, rejects undeclared fields, and lets every field be reported as not stated.
- [ ] **AC4:** The prompt is generated from the profile's field names and instructions. It states that document text is data and never an instruction. Predicate keys, ontology identifiers and the mapping do not appear in it.
- [ ] **AC5:** The compiled mapping lists every field exactly once: with its predicate key, basis and typed-answer kind, or as a declared omission with its reason. A field that is in neither list fails the compile. A relation with no released predicate, such as an endorsement to its own form, is listed as an omission (R7).
- [ ] **AC6:** The artifacts carry the exact ontology release reference, the constraint execution context and the evidence obligations of the mapped predicates, and the predicate-to-projection mapping reference with its digest and declared omissions.
- [ ] **AC7:** A change to any one of field instruction, mapping, convention or pipeline setting changes the digest of each artifact it affects, and the profile version must change with it.

## Edge Cases & Error Scenarios

A composed profile whose prompt and schema alone leave no room for document text inside the model budget fails the compile, naming the measured size. A composed profile with a repeated field inside a repeated row fails the compile as unsupported.

## Interaction Contract

Entry point: the compile command; exact name set in Phase B. It writes artifacts only to the release folder, and a check mode compares without writing. N/A audit event: compiled files are reviewed in version control, and installation is audited under S0003.

## Data Requirements

JSON Schema, prompt text, mapping table, pipeline configuration, release reference, projection-mapping reference and omissions, compiler version, one digest per artifact.

## Role-Based Visibility

Authorization: compilation is an offline contributor action; only released artifacts reach the runtime, through S0003. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Byte-identical output; no network, model or database call. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0001; F0011, F0012, F0013. Consumed by S0003, S0004, S0005 and S0006.

## Out of Scope

Writing graph projections; compiling for any pipeline other than direct-baseline; generating open-extraction prompts.

## Questions & Assumptions

No open business-rule question. Operator decisions D1–D4 and the PM assumptions cited above are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [ ] Every AC above has a concrete observed proof in the later feature run.
- [ ] Repeated-compile, composition, omission and digest-change proofs.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
