# F0024 — GL vertical slice

**Status:** Planned
**Phase:** v0.1B
**Roadmap:** Later

## Overview

The GL vertical slice proves actual model interpretation through evidence review and canonical acceptance to the bounded F0065 guideline assessment, with exact rule/fact/evidence lineage and explicit time context (sections 86, 124).

Source: `planning-mds/architecture/master-blueprint.md` section 95 (epic roadmap) and section 115.3 (sequencing). Governing ADRs: [ADR-0005](../../architecture/decisions/ADR-0005-three-plane-knowledge-model.md), [ADR-0006](../../architecture/decisions/ADR-0006-factslot-defines-canonical-semantic-identity.md), [ADR-0010](../../architecture/decisions/ADR-0010-provenance-is-mandatory.md).

## Requirement-ownership amendment (2026-11-08)

The 2026-11-08 review of the master blueprint against the feature portfolio assigned these requirements to this feature (master blueprint section 106.3). Carry them into the PRD and stories when the feature is planned; the feature status is unchanged.

- **Dependencies:** F0013, F0065 (previously F0001, F0013, F0065).
- Prove the ADR-0038 acceptance example - a broker requests a $5M limit, the issued policy records $2M; both assertions stay, the answer shows requested versus issued terms, and the request is not promoted.

## Documents

The integrated slice depends directly on F0013's GL vocabulary, alongside the existing F0001 and F0065 dependencies. Its interpretation and assessment must identify the ontology release used, preserve missing inputs as `UNKNOWN` where required by F0065, and retain exact fact/rule/evidence lineage from the first stored assessment.

The PRD, STATUS, GETTING-STARTED, and story files are authored by the `plan` action (Phase A and Phase B). Until then this folder is a reserved identifier; the feature shard is `planning-mds/kg-source/features/F0024.yaml`.

## Stories

| ID | Title | Status |
|----|-------|--------|

**Total Stories:** 0

## Scope amendment and required story acceptance (2026-09-07)

- Run actual interpretation over the synthetic GL package, follow the governed review/commit path, and compare the accepted each-occurrence limit with the reviewed fictional guideline using F0065.
- Show the rule version, comparison, evidence, and time basis; no model confidence may authorize acceptance or approval.
- Include wrong high-confidence extraction and missing/conflicting-input variations. Mocked interpretation alone does not satisfy the end-to-end acceptance.
- Depends on F0065 for assessment integration; existing extraction/commit foundations remain prerequisites.

Reference: [EX-GL-001](../../examples/neurosymbolic-gl/README.md), [cases](../../examples/neurosymbolic-gl/cases.md), and [F0065](../F0065-grounded-gl-guideline-assessment/README.md). These requirements must be carried into this feature's PRD/stories when planned; runtime and feature status remain Planned.

## Docling-Graph scope amendment (2026-09-15) — withdrawn 2026-11-08

> **Withdrawn 2026-11-08.** The operator Rejected [ADR-0060](../../architecture/decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md). Requirements below that are specific to Docling-Graph (templates, compiled Graph configuration, run-owned extraction graphs, upstream chunk/item provenance, Graph quality gates) no longer apply. Pipeline-neutral requirements (checkpoint before model, zero-reconversion reuse, honest evidence precision, idempotent authorized commit, isolation from canonical tables) still apply to the direct-baseline pipeline. The text is kept as history.

[ADR-0060](../../architecture/decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md) governed this planned work until the operator Rejected it on 2026-11-08; see the withdrawal note above.

- Run the real F0005/F0015/F0016 pipeline from source conversion through reviewed/accepted facts and the F0065 assessment. A direct-vLLM baseline run or mocked graph adapter does not establish migration acceptance.
- Keep the parse artifact and run outputs traceable through evidence, canonical facts, and the assessment. Report extraction failures separately from deterministic rule failures.

## Operator scope decision (2026-12-30)

- F0015 now owns the extraction-field-to-predicate mapping. This feature keeps the integrated real-model proof through review, canonical acceptance and assessment.

Source: [roadmap review, second review](../../architecture/roadmap-review-2026-12-30.md). The feature status is unchanged.

- F0065's real-model reproduction criterion (S0006) moves here with its rework: actual interpretation through review and acceptance into the assessment, compared with independently authored expected results.

(Operator decision 2026-12-30, F0065 H1.)
