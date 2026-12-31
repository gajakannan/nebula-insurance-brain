# F0044 — Expanded Entity 360

**Status:** Planned
**Phase:** v0.2A
**Roadmap:** Later

## Overview

Entity 360 grows to relationships, conflicts, decisions, learned insights, and conversation with valid-as-of and known-as-of controls (section 70).

Source: `planning-mds/architecture/master-blueprint.md` section 95 (epic roadmap) and section 115.3 (sequencing). Governing ADRs: [ADR-0036](../../architecture/decisions/ADR-0036-nebula-keeps-a-native-semantic-ux-onyx-is-a-reference-implementation.md). Likely predecessors (inferred, confirm at Phase B): F0023.

## Documents

The PRD, STATUS, GETTING-STARTED, and story files are authored by the `plan` action (Phase A and Phase B). Until then this folder is a reserved identifier; the feature shard is `planning-mds/kg-source/features/F0044.yaml`.

## Stories

| ID | Title | Status |
|----|-------|--------|

**Total Stories:** 0

## Operator scope decision (2026-12-30)

Moved here from F0023, under proposed [ADR-0070](../../architecture/decisions/ADR-0070-account-party-and-role-model.md):

- The account hierarchy view rolls owned policies up, so each appears once. A master program shows its linked local policies.
- Parent and child accounts are shown as recorded. The designated parent may be a minority owner's account; never infer a parent from ownership.
- Ownership interests appear with percentages in their own section, outside the roll-up.

Phase A must name the producer of parent-account and ownership facts, because no v0.1 extraction supplies them. Showing these views to external viewers waits for [F0070](../F0070-role-derived-access/README.md).

Source: [roadmap review, second review](../../architecture/roadmap-review-2026-12-30.md). The feature status is unchanged.
