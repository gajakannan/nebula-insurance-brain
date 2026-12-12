# F0013 — Insurance Core GL ontology — Status

**Overall Status:** Planned — plan run `2026-12-11-f7db6927` (A+B, new) complete; Phase B rework run `2026-12-11-55bce0f4` re-approved 2026-12-12 (`approve-phase-b`); plan-review precedes the feature action
**Last Updated:** 2026-12-12
**Plan Run:** `2026-12-11-f7db6927` (A+B, new)
**Phase A:** Approved 2026-12-12 — operator reply `approve phase a`
**Phase B:** Approved 2026-12-12 — operator token `approve-phase-b` ([assembly plan](feature-assembly-plan.md), proposed [ADR-0084](../../architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md); story amendments R1–R3 confirmed); re-approved 2026-12-12 in rework run `2026-12-11-55bce0f4` (`approve-phase-b`; ADR-0084 D3 answer-boundary basis check, R4)
**Feature Run:** Not started
**Implementation:** Not started; 0/46 ACs with observed proof

## Story Checklist

| Story | Title | Status |
|---|---|---|
| F0013-S0001 | [Author the insurance-core vocabulary](F0013-S0001-author-insurance-core-vocabulary.md) | Draft |
| F0013-S0002 | [Model policies, terms and product composition](F0013-S0002-model-policies-terms-and-product-composition.md) | Draft |
| F0013-S0003 | [Author GL coverage, forms, triggers and limit bases](F0013-S0003-author-gl-coverage-forms-triggers-and-bases.md) | Draft |
| F0013-S0004 | [Register qualified GL money predicates](F0013-S0004-register-qualified-gl-money-predicates.md) | Draft |
| F0013-S0005 | [Declare GL completeness and expected forms](F0013-S0005-declare-gl-completeness-and-expected-forms.md) | Draft |
| F0013-S0006 | [Compile, install and activate the GL release](F0013-S0006-compile-install-and-activate-gl-release.md) | Draft |
| F0013-S0007 | [Prove GL cases and reproducible delivery](F0013-S0007-prove-gl-cases-and-reproducible-delivery.md) | Draft |

## Story × Role Progress

Not started. The feature action fills these cells (not-started / in-progress / done / not-in-scope; review columns PASS/FAIL). No UI or AI/model scope is planned.

| Story | Backend | Frontend | AI | QA | Code Review | Security | DevOps | Overall |
|---|---|---|---|---|---|---|---|---|
| F0013-S0001 | not-started | not-in-scope | not-in-scope | not-started | not-started | not-started | not-started | Draft |
| F0013-S0002 | not-started | not-in-scope | not-in-scope | not-started | not-started | not-started | not-started | Draft |
| F0013-S0003 | not-started | not-in-scope | not-in-scope | not-started | not-started | not-started | not-started | Draft |
| F0013-S0004 | not-started | not-in-scope | not-in-scope | not-started | not-started | not-started | not-started | Draft |
| F0013-S0005 | not-started | not-in-scope | not-in-scope | not-started | not-started | not-started | not-started | Draft |
| F0013-S0006 | not-started | not-in-scope | not-in-scope | not-started | not-started | not-started | not-started | Draft |
| F0013-S0007 | not-started | not-in-scope | not-in-scope | not-started | not-started | not-started | not-started | Draft |

## Backend Progress

- [ ] Insurance-core module with all §23 classes and GL-slice relations.
- [ ] GL module with coverage, forms, triggers and ten limit bases.
- [ ] Registered qualified GL money predicates and legacy inventory.
- [ ] Declared complete-limit and expected-forms constraints.
- [ ] Composed release compiled, installed, impact-reported and activated.

## Frontend / AI Progress

N/A — no new UI, model calls, parsing or extraction producer.

## Cross-Cutting

- [ ] PostgreSQL proof of install, registry resolution, refusals and commits.
- [ ] GL-owned Cedar Bridge and ontology-release cases on production IRIs.
- [ ] RDF/JSON-LD round trip and `semantic_rdf` gate.
- [ ] At least 80% changed executable-code coverage and exact AC evidence.

## Required Role Matrix

Set by the Architect in Phase B (plan run `2026-12-11-f7db6927`); reconfirmed at feature G0.

| Role | Required | Reason |
|---|---|---|
| Backend Developer | Yes | Runtime qualifier support and module content |
| Quality Engineer | Yes | PostgreSQL and example proofs |
| Code Reviewer | Yes | Contract and runtime changes |
| Security Reviewer | Yes | New resolution reasons on the commit path; no new grant |
| DevOps | Yes | CI release checks |
| Frontend Developer | No | No UI |
| AI Engineer | No | No model calls |
| Architect | Yes | G0 reconciliation and implementation review |

## Story Signoff Provenance

Append-only. The feature action records story-level review provenance here.

| Story | Role | Decision | Run | Date | Evidence |
|---|---|---|---|---|---|
