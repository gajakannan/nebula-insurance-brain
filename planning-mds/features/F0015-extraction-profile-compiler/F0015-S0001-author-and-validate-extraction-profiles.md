# F0015-S0001 — Author and validate extraction profiles

**Story ID:** F0015-S0001
**Feature:** F0015 — Extraction Profile compiler
**Title:** Author and validate extraction profiles
**Priority:** Critical
**Phase:** MVP — v0.1A
**Status:** Not Started

## User Story

**As a** domain steward (Sameer)
**I want** to author an extraction profile as reviewed data that names each field, the released predicate it answers, its limit basis and its reading conventions, and to have every defect refused offline with a named reason
**So that** what Nebula extracts and what each value means is reviewed once, and no profile can point at a meaning the ontology does not have.

## Context & Background

Today a profile is a hand-written Python class with two limit fields. Its YAML files are documentation that nothing parses, and a field name carries no meaning that F0018 accepts. The operator decided on 2026-12-30 that F0015 owns the mapping from field to predicate key, limit basis and typed answer, and fixed the v0.1 field list. ADR-0015 requires profiles to be composable. PM assumptions A1, A2, A7 and A11 are in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** A valid profile declares a stable ID, an immutable version, the ontology release it is written against, and for every field: a name, a plain-language instruction, a value kind, whether it repeats, its evidence requirement, and either one released predicate mapping or an explicit "no v0.1 answer" declaration with a reason. Validation passes offline and returns a digest that does not depend on key order.
- [ ] **AC2:** A field that names a predicate missing from the release, a value kind that differs from the predicate's type, a missing or unknown basis on a predicate that requires one, or an undeclared code list is rejected. Each of the four defects has its own reason code.
- [ ] **AC3:** A profile that supplies a Python import path, a module or class name, executable code, a model endpoint or a raw prompt override is rejected. Profiles are data only.
- [ ] **AC4:** A profile composes one base and zero or more extensions (A1). An extension may add fields. Redefining a field, predicate mapping or convention that the base already declares is rejected, naming both files.
- [ ] **AC5:** Reading conventions are explicit (D2): a profile that can produce money declares the currency a bare "$" means, and a profile that can produce dates declares the numeric date order. A profile may also declare which form-number pattern belongs to which issuer (R1). A profile without the needed declaration is rejected; no default is applied.
- [ ] **AC6:** A profile for an `OPEN` or `TEMPLATE_AND_OPEN` section is rejected, because v0.1 compiles the TEMPLATE route only (ADR-0063).
- [ ] **AC7:** Validation reads files only: it makes no network, model or database call.

## Edge Cases & Error Scenarios

Two extensions that add the same field name are rejected. An empty field list is rejected. A field that maps to a predicate whose subject is a different kind of thing from the document section is rejected. A profile version that was already released cannot be changed in place; the change needs a new version.

## Interaction Contract

Entry point: an offline validation command on the existing ontology command line; exact name set in Phase B. Input is authored files; output is pass with digest, or every error with file, path and reason. Validation writes nothing, so it has no audit event.

## Data Requirements

Profile identity and version, release reference, field list (name, instruction, value kind, repetition, evidence requirement, predicate mapping or declared omission, basis, code list), conventions, composition references, sources, digest.

## Role-Based Visibility

Authorization: any contributor with repository access can validate. Release review follows S0003. Validation grants no runtime access. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Deterministic digest; offline. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

F0012 and F0013 released modules, F0011 schema contracts, F0014 profile authoring path. Consumed by S0002.

## Out of Scope

A profile editing screen (F0031); tenant-specific profiles; new ontology predicates; OPEN-route profiles (F0066).

## Questions & Assumptions

No open business-rule question. Operator decisions D1–D4 and the PM assumptions cited above are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [ ] Every AC above has a concrete observed proof in the later feature run.
- [ ] One positive fixture and one negative fixture per refusal reason.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
