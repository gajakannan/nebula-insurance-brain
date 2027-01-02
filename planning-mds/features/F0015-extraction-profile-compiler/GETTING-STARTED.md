# F0015 — Extraction Profile compiler — Getting Started

**Status:** Planning. Nothing in this feature is implemented yet, so there are no F0015 commands to run. The feature action replaces this page with observed commands.

## Prerequisites

- Sibling checkouts of `nebula-agents` and this repository, with `NEBULA_PRODUCT_ROOT` set to this repository's absolute path.
- The Compose PostgreSQL service for installation and F0018 check proofs.
- The local model service for the S0007 measurement only. All other proofs run without it.

## Read First

1. [PRD](PRD.md), especially the field list, decisions D1–D4 and assumptions A1–A15.
2. [Stories and acceptance checklist](acceptance-criteria-checklist.md).
3. [Feature assembly plan](feature-assembly-plan.md) and [extraction-profile design](extraction-profile-design.yaml) for build order, contracts and field mappings.
4. [F0014 getting started](../archive/F0014-document-profile-model/GETTING-STARTED.md) for the document-profile and release commands this feature extends.

## Current Code This Feature Changes

| Concern | Path |
|---|---|
| Hand-written proof templates | `neuron/packages/brain-extraction/src/brain_extraction/profiles.py` |
| Direct-baseline pipeline and token check | `neuron/packages/brain-extraction/src/brain_extraction/graph_interpretation.py`, `context_guard.py`, `openai_compatible_adapter.py` |
| Worker and submitter | `neuron/packages/brain-ingestion/src/brain_ingestion/document_worker.py`, `submission.py` |
| Release compiler and impact report | `engine/packages/brain-ontology/src/brain_ontology/compiler.py`, `impact.py`, `profiles.py` |
| Document profiles and releases | `profiles/documents/`, `ontology/releases/insurance-documents/` |
| F0018 source check, not changed | `engine/packages/brain-commits/src/brain_commits/policy.py` |
