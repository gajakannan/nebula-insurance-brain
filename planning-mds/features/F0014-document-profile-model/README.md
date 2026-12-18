# F0014 — Document Profile model

**Status:** Planned — Phase A and Phase B approved 2026-12-18 in plan run `2026-12-17-0595a5ba`; reworked in plan run `2026-12-17-7291e063` after plan review `2026-12-17-dc5ddcff` (Phase A and Phase B re-approved 2026-12-18; decisions D5–D8, 57 ACs, reconciliation R7–R10); a fresh plan-review precedes the feature action
**Phase:** v0.1A
**Roadmap:** Now (2026-12-15 roadmap review)

## Overview

Document profiles select which ontology modules and extraction profiles apply to a document type and business context (section 7). Nebula selects the released profile before the direct-baseline extraction pipeline executes.

Source: `planning-mds/architecture/master-blueprint.md` section 95 (epic roadmap) and section 115.3 (sequencing). Governing ADRs: [ADR-0014](../../architecture/decisions/ADR-0014-document-profiles-drive-interpretation.md).

## Requirement-ownership amendment (2026-11-08)

The 2026-11-08 review of the master blueprint against the feature portfolio assigned these requirements to this feature (master blueprint section 106.3). Carry them into the PRD and stories when the feature is planned; the feature status is unchanged.

- **Dependencies:** F0004, F0012 (previously F0001).
- ADR-0060 was Rejected by the operator on 2026-11-08 (the reopen decision this feature previously recorded). Plan against the direct-baseline pipeline (ADR-0055) and the ADR-0074 execution controls.
- Carry master blueprint 107.4 and ADR-0039 rule 6: a profile declares expected forms, pages and attachments; each package records expected versus received and is INCOMPLETE when a component is missing.

## Documents

- [PRD](PRD.md) — scope, operator decisions D1–D4 (G1, 2026-12-17), D5–D8 (rework G1, 2026-12-17) and PM assumptions A1–A13
- [Personas](personas.md)
- [Acceptance criteria checklist](acceptance-criteria-checklist.md) — 57 ACs
- [STATUS](STATUS.md)
- [GETTING-STARTED](GETTING-STARTED.md)
- [Feature assembly plan](feature-assembly-plan.md), [document-profile design](document-profile-design.yaml), [vocabulary module design](vocabulary-module-design.yaml) — Phase B; governing [ADR-0085](../../architecture/decisions/ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md) (Proposed)

The feature shard is `planning-mds/kg-source/features/F0014.yaml`. The dated amendments below are preserved as history; the PRD carries their requirements.

## Stories

| ID | Title | Status |
|----|-------|--------|
| [F0014-S0001](F0014-S0001-author-and-validate-document-profiles.md) | Author and validate document profiles | Not Started |
| [F0014-S0002](F0014-S0002-author-vocabulary-only-loss-run-modules.md) | Author vocabulary-only loss-run modules | Not Started |
| [F0014-S0003](F0014-S0003-release-profiles-with-an-exact-ontology-release.md) | Release profiles with an exact ontology release | Not Started |
| [F0014-S0004](F0014-S0004-declare-document-classification-at-intake.md) | Declare document classification at intake | Not Started |
| [F0014-S0005](F0014-S0005-select-one-released-profile-before-extraction.md) | Select one released profile before extraction | Not Started |
| [F0014-S0006](F0014-S0006-record-expected-versus-received-package-components.md) | Record expected versus received package components | Not Started |
| [F0014-S0007](F0014-S0007-read-profile-selection-and-package-completeness.md) | Read profile selection and package completeness | Not Started |
| [F0014-S0008](F0014-S0008-prove-profile-cases-and-reproducible-delivery.md) | Prove profile cases and reproducible delivery | Not Started |

**Total Stories:** 8

## Docling-Graph scope amendment (2026-09-15) — withdrawn 2026-11-08

> **Withdrawn 2026-11-08.** The operator Rejected [ADR-0060](../../architecture/decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md). Requirements below that are specific to Docling-Graph (templates, compiled Graph configuration, run-owned extraction graphs, upstream chunk/item provenance, Graph quality gates) no longer apply. Pipeline-neutral requirements (checkpoint before model, zero-reconversion reuse, honest evidence precision, idempotent authorized commit, isolation from canonical tables) still apply to the direct-baseline pipeline. The text is kept as history.

> **F0005 outcome (2026-10-28) supersedes the scope amendment below.** Graph dense was qualified live and rejected (F0005 run `2026-10-25-4020923b`, PR #30).
> - **Defaults:** `direct-baseline` and the v1 writer stay the defaults.
> - **ADR-0060 status:** **Rejected** by the operator on 2026-11-08 (the reopen decision).
> - **Plan** against the direct baseline and the accepted execution controls in [ADR-0074](../../architecture/decisions/ADR-0074-local-document-job-execution-controls.md). The Docling-Graph-specific requirements below are withdrawn.
> - **A Graph re-plan must also carry** F0005's activation preconditions (SEC-F5-M1 converter isolation, Docling ≥ 2.132 / pillow ≥ 13 requalification, the SEC-F5-L4 residual) and its qualification process fixes: commit the corpus with its generation command, write `commands.log` at execution time, retain predicted values, add a table-aware baseline, and define OCR-count semantics in the AC. Source: the [F0005 PM closeout](../../operations/evidence/runs/2026-10-25-4020923b/pm-closeout.md).

[ADR-0060](../../architecture/decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md) governed this planned work until the operator Rejected it on 2026-11-08; see the withdrawal note above.

- Pass the selected profile/version to the F0015 compiler and F0016 run; do not delegate tenant policy, document classification authority, or ontology release selection to upstream graph inference.

## Statements, time, and governance scope amendment (2026-09-25)

[ADR-0063](../../architecture/decisions/ADR-0063-open-statements-and-signature-alignment.md) govern this planned work. Carry these requirements into the feature PRD and stories when the feature is planned; the feature status is unchanged. Examples: [statements, time, and governance](../../examples/statements-time-and-governance.md).

- Each document profile section declares `interpretation_route` (`TEMPLATE`, `OPEN`, `TEMPLATE_AND_OPEN`). v0.1 GL profiles use `TEMPLATE`; `OPEN` is activated per profile only after F0066's parity gate (ADR-0063).
- **v0.1 scope guard (validate finding P-2):** this feature's Phase A admits only the storage fields, contract checks, and review/display hooks listed here. Alignment, automated deciders, fingerprint-driven scheduling, and time-mention resolution that replaces template fields stay in v0.2+ unless the operator amends the scope (BLUEPRINT §4.11).
