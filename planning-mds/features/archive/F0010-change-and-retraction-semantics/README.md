# F0010 — Change/retraction semantics

**Status:** Done / Archived — remediation approved 2026-12-07 (feature run `2026-12-07-f3dec3e8`; original archive 2026-11-30)
**Archived:** 2026-11-30
**Remediation:** `2026-12-07-f3dec3e8` approved after resolving audit `2026-12-07-bd6422fb`; ADR-0083 Accepted 2026-12-07.
**Phase:** v0.1A
**Roadmap:** Completed
**Plan Run:** `2026-11-29-010bdb00` (Phase A and Phase B approved 2026-11-29)

## Overview

Explicit change semantics distinguish a legitimate endorsement from a bad extraction correction (section 16).

Source: `planning-mds/architecture/master-blueprint.md` section 95 (epic roadmap) and section 115.3 (sequencing). Governing ADRs: [ADR-0009](../../../architecture/decisions/ADR-0009-explicit-change-semantics.md).

## Requirement-ownership amendment (2026-11-08)

The 2026-11-08 review of the master blueprint against the feature portfolio assigned these requirements to this feature (master blueprint section 106.3). Carry them into the PRD and stories when the feature is planned; the feature status is unchanged.

- **Dependencies:** F0008, F0009 (previously F0001).
- Carry ADR-0043 rule 2: source withdrawal, canonical retraction, access revocation and authorized deletion are four distinct event types with distinct effects. F0018 records them; F0026 proves deletion and restore.

## Shipped contract carry-in: ADR-0077/ADR-0078 (2026-11-21)

F0007 and F0008 shipped [ADR-0077](../../../architecture/decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md) (FactSlot identity, `fact-answer/v1`) and [ADR-0078](../../../architecture/decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md) (`fact-temporal/v1`, close-only versions). Both are Accepted. The handoffs below come from those records' Consequences sections. Bind Phase B to the as-built contract (master blueprint sections 13 and 14, "As built"), not to the original sketch. The feature status is unchanged.

- F0010 owns the change-reason vocabulary. F0008 kept the existing seven values (ADR-0078 consequences).
- Information-state guard (ADR-0078 D8): a `PRESENT` predecessor can be superseded only by `PRESENT` or `EXPLICIT_NEGATIVE`, and anything else is refused with `state_supersession_refused`. Phase B must decide how a retraction of a wrongly extracted value is represented under this guard, by ending its validity or by a governed exception, and record it as an ADR-0078 amendment if the guard changes.
- An end revision, meaning the same answer, start and basis with only the end changed, is not a succession. A retraction design must keep that distinction.

## Documents

| Document | Purpose |
|---|---|
| [PRD](PRD.md) | Phase A requirements and assumptions A1–A5 |
| [Personas](personas.md) | Existing persona jobs |
| [Acceptance checklist](acceptance-criteria-checklist.md) | 42 ACs and required proof |
| [STATUS](STATUS.md) | Planning status and role matrix |
| [Assembly plan](feature-assembly-plan.md) | Phase B design, AC-to-proof map |
| [Contract inventory](contract-inventory.yaml) | F0011 schema consumers |
| [Worked examples](worked-examples.md) | Synthetic EX-CHG-001–007 |
| [Contract examples](contract-examples.json) | change-reason-policy/v1 positive document and 22 evaluation cases |
| [ADR-0083](../../../architecture/decisions/ADR-0083-reason-aware-change-semantics-and-lifecycle-events.md) | Accepted 2026-12-07; amends ADR-0078 D8 |
| [GETTING-STARTED](GETTING-STARTED.md) | Planning resume and carry-ins |

## Stories

| ID | Title | Status |
|----|-------|--------|
| [F0010-S0001](F0010-S0001-define-governed-change-reasons.md) | Define governed change reasons | Done |
| [F0010-S0002](F0010-S0002-separate-endorsement-supersession-from-correction.md) | Separate endorsement supersession from erroneous-extraction correction | Done |
| [F0010-S0003](F0010-S0003-retract-wrongly-extracted-values.md) | Retract wrongly extracted values without rewriting history | Done |
| [F0010-S0004](F0010-S0004-keep-lifecycle-events-distinct.md) | Keep source withdrawal, retraction, revocation and deletion distinct | Done |
| [F0010-S0005](F0010-S0005-read-change-history-under-current-authority.md) | Read change history under current authority | Done |
| [F0010-S0006](F0010-S0006-prove-compatible-change-semantics-delivery.md) | Prove compatible change-semantics delivery | Done |

**Total Stories:** 6
