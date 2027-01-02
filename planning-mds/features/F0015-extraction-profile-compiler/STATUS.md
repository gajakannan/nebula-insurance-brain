# F0015 — Extraction Profile compiler — Status

**Overall Status:** Planned — plan rework approved (Phase A and Phase B); a fresh plan-review precedes the feature action
**Last Updated:** 2027-01-01
**Plan Run:** `2027-01-01-7e900ab2` (A+B rework); previous `2027-01-01-ddbed5f3` (A+B, new)
**Plan Review:** `2027-01-01-54fae024` — CONDITIONALLY READY (2 high, 5 medium, 2 low)
**Phase A:** Re-approved — operator token `approve-phase-a` (R8–R11, A16–A17)
**Phase B:** Re-approved — operator token `approve-phase-b` (ADR-0087 Proposed; R1–R11 confirmed)

## Story Checklist

| Story | Title | Status |
|---|---|---|
| [F0015-S0001](F0015-S0001-author-and-validate-extraction-profiles.md) | Author and validate extraction profiles | Not Started |
| [F0015-S0002](F0015-S0002-compile-profiles-into-reproducible-artifacts.md) | Compile profiles into reproducible artifacts | Not Started |
| [F0015-S0003](F0015-S0003-release-gl-extraction-profiles.md) | Release the GL extraction profiles | Not Started |
| [F0015-S0004](F0015-S0004-map-extracted-values-to-typed-answers.md) | Map extracted values to typed answers | Not Started |
| [F0015-S0005](F0015-S0005-budget-and-split-long-documents.md) | Budget and split long documents | Not Started |
| [F0015-S0006](F0015-S0006-run-compiled-profiles-through-one-port.md) | Run compiled profiles through one extraction port | Not Started |
| [F0015-S0007](F0015-S0007-measure-profiles-and-hand-off-to-f0016.md) | Measure the profiles and hand off to F0016 | Not Started |

## Planning Deliverables

Phase A: PRD, personas, seven story files (53 ACs) and the acceptance checklist. Phase B: [feature assembly plan](feature-assembly-plan.md), [extraction-profile design](extraction-profile-design.yaml), proposed [ADR-0087](../../architecture/decisions/ADR-0087-compiled-extraction-profiles-and-released-field-mapping.md), story amendments R1–R11, [worked examples](../../examples/extraction-profiles.md) and kg-source bindings. Schemas are specified in the plan and authored in the feature action.

## Story × Role Progress

No implementation has started. Cells advance only on observed implementation, test or review proof in the feature action.

## Required Signoff Roles

Set by the Architect in Phase B; see the [assembly plan](feature-assembly-plan.md#required-role-matrix).

| Role | Required | Why Required | Set By | Date |
|---|---|---|---|---|
| Backend Developer | Yes | Compiler, migration 0023, install and mapping | Architect (Phase B) | 2027-01-01 |
| AI Engineer | Yes | Prompt, planner, port, worker and measurement | Architect (Phase B) | 2027-01-01 |
| Quality Engineer | Yes | Corpus independence, outcome and refusal proofs | Architect (Phase B) | 2027-01-01 |
| Code Reviewer | Yes | Contracts, runtime and migration | Architect (Phase B) | 2027-01-01 |
| Security Reviewer | Yes | Untrusted text in prompts, new scoped table, converter dependency | Architect (Phase B) | 2027-01-01 |
| DevOps | Yes | Migration, CI release check and dependency lock | Architect (Phase B) | 2027-01-01 |
| Architect | Yes | ADR-0087 proof and ADR-0045 share | Architect (Phase B) | 2027-01-01 |

## Story Signoff Provenance

| Story | Role | Reviewer | Verdict | Evidence | Date | Notes |
|---|---|---|---|---|---|---|

No entries yet. Execution evidence belongs under the feature run's operations evidence package.

## Deferred Non-Blocking Follow-ups

| Follow-up | Why deferred | Tracking link | Owner |
|---|---|---|---|
| Store mapped assertions, then activate the release | Operator decision D1 | [F0016](../F0016-semantic-interpretation-runs/README.md) | Backend |
| Resolve named insured, carrier, form and coverage references | Entity resolution is a separate feature | [F0017](../F0017-deterministic-entity-resolution/README.md) | Backend |
| Accuracy thresholds for extraction | Operator decision D4 | F0026 | Quality Engineer |
| Profile editing screen | No UI in v0.1 | F0031 | Product Manager |

## Tracker Sync Checklist

- [x] Feature shard notes updated; registry and roadmap compiled.
- [x] Story index regenerated and story validation passes.
- [x] Tracker validation passes.
- [x] Required signoff matrix set by the Architect in Phase B.
