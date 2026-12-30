# F0070 — Role-derived access and decision rights

**Status:** Planned
**Phase:** v0.2A (provisional until Phase A)
**Roadmap:** Later

## Overview

Confirmed role assignments decide which accounts, submissions and policies an external person can reach, and which decisions carrier staff can make. This is the F0002-successor scope amendment that proposed [ADR-0070](../../architecture/decisions/ADR-0070-account-party-and-role-model.md) section 5 requires.

Reserved by the operator decision of 2026-12-30, which split it from [F0023](../F0023-minimal-entity-360/README.md) ([review, R3 and D4](../../architecture/roadmap-review-2026-12-30.md)). Governing records: ADR-0070 (Proposed) and [ADR-0062](../../architecture/decisions/ADR-0062-current-authorization-and-durable-decisions.md) (Accepted, and unchanged until this feature amends it).

## Requirements to carry into the PRD

These restate ADR-0070 section 5 and its proof gate 4.

- An external person reaches only the scopes of their current roles. An account role reaches that account, its submissions and the policies it owns; a policy-term or submission role reaches only that item. Nothing cascades to parents, children, siblings or programs.
- Carrier staff read under their existing broad grants. A decision or change also needs a matching current role, including its coverage qualifier.
- Only a role confirmed by an authoritative source counts. A role read from a document grants nothing. Confirmation binds to the exact role version.
- Ending a role ends its access at once, including for historical reads.
- The role check is a typed restriction in the ADR-0062 evaluator. Every allow and deny is audited.
- Acceptance also covers role expiry, renewal terms and evidence that spans accounts.

Examples: [EX-PC-018 and EX-PC-019](../../examples/commercial-pc-account/cases.md).

## Boundaries

- Until this feature ships, access uses existing grants and no external viewer is supported.
- Account hierarchy and ownership screens belong to [F0044](../F0044-expanded-entity-360/README.md).
- The CRM's own access changes follow the [cross-repository plan](../../architecture/account-model-cross-repo-plan.md).

## Documents

The PRD, STATUS, GETTING-STARTED, and story files are authored by the `plan` action (Phase A and Phase B). Until then this folder is a reserved identifier; the feature shard is `planning-mds/kg-source/features/F0070.yaml`.

## Stories

| ID | Title | Status |
|----|-------|--------|

**Total Stories:** 0
