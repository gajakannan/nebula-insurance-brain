# F0014-S0007 — Read profile selection and package completeness

**Story ID:** F0014-S0007
**Feature:** F0014 — Document Profile model
**Title:** Read profile selection and package completeness
**Priority:** High
**Phase:** MVP — v0.1A
**Status:** Done

## User Story

**As a** business reviewer (Rosa)
**I want** read-only access to a document's current classification and recorded profile selections, and a package's completeness with each missing or undetermined component named
**So that** Document 360 and Entity 360 can later show why a document was interpreted the way it was and what a package is missing, without revealing anything outside my scope.

## Context & Background

Operator decision D1 (G1, 2026-12-17) adds a read-only HTTP route group to the runtime scope. The API is session-authenticated (F0021) and publishes contracts through the F0011 offline bundle. ADR-0039 rule 3 forbids revealing restricted evidence through a missingness explanation. PM assumption A13 is in the [PRD](PRD.md#risks--assumptions).

## Acceptance Criteria

- [ ] **AC1:** Given an authenticated tenant member in the document's tenant/knowledge base, when they read a document's profile information, then the response contains the current classification, its supersession history and every recorded selection or refusal with profile ID, version, digest and release reference.
- [ ] **AC2:** Given the same member reading a package, the response contains the latest completeness state, expected, received, missing and undetermined components (forms by scoped identifier), processing completeness, source freshness and the recorded time of the result.
- [ ] **AC3:** Given a nonmember, a cross-tenant or cross-knowledge-base caller, a caller denied read on the artifact or on any package member artifact (R6), a caller whose membership was revoked, a package with no member to decide read on (fail closed, D8), or an unknown identifier, the response is the same not-found ProblemDetails for all of them and contains no component, form or document name (A13).
- [ ] **AC4:** An unauthenticated request is rejected by the existing session contract; the route performs no write and accepts only read methods; any other method is refused.
- [ ] **AC5:** The response payloads are published as versioned schemas in the F0011 offline contract bundle and the OpenAPI document, and the observed responses validate against them.
- [ ] **AC6:** Reading never recomputes completeness or reselects a profile; repeated reads return the same recorded result until a new result is recorded.

## Edge Cases & Error Scenarios

A document with only a refused selection shows the refusal reason. A package whose latest result is `UNDETERMINED` shows the undetermined components without implying absence. A document that belongs to no package returns its profile information and no package reference. A member read after the caller's membership is revoked returns not-found under current authority. A member retained by a content-only job shows processing `NOT_INTERPRETED`. An undetermined coverage form shows its reason (`COVERAGE_TRIGGER_UNKNOWN` or `COVERAGE_TRIGGER_CONFLICT`) without implying absence.

## Interaction Contract

Entry point: read-only API routes for a document's profile information and a package's completeness, called by a session-authenticated principal (later by F0022/F0023 screens). Display-only: no edit, save or submit. Allowed: tenant members with current membership in the tenant/knowledge base. Refused: unauthenticated, nonmember, revoked, cross-scope, unknown, empty member set. Evidence: the response equals the latest recorded classification, selection and completeness from S0004 to S0006.

## Data Requirements

Read payloads as listed in AC1 and AC2; ProblemDetails errors. Route paths, resource types, grants and payload shapes are Phase B decisions.

## Role-Based Visibility

Tenant members and reviewers read within their current tenant/knowledge base. Nonmembers and cross-scope callers receive not-found without existence leakage. No principal gains write authority. See the [PRD role matrix](PRD.md#role-based-access).

## Non-Functional Expectations

Read latency measured and recorded; no budget invented. Errors use ProblemDetails. At least 80% changed executable-code coverage in the later feature run.

## Dependencies

S0004, S0005, S0006; F0021 session-authenticated API; F0011 offline contract bundle. Consumers F0022 and F0023.

## Out of Scope

Screens (F0022, F0023); write routes; per-document evidence restrictions beyond tenant/knowledge-base scope (F0018/F0026); search or listing of all packages.

## Questions & Assumptions

No open business-rule question. Operator decisions D1 and D8 and PM assumption A13 are in the [PRD](PRD.md#risks--assumptions).

## Definition of Done

- [x] Every AC above has a concrete observed proof in the later feature run (run `2026-12-18-bfac554b`).
- [ ] API tests for in-scope, nonmember, cross-tenant, cross-KB, unknown and unauthenticated cases; schema validation of responses.
- [ ] Documentation and tracker state reflect observed results.
- [ ] Required story-level review provenance is appended to STATUS.md in the feature action.
