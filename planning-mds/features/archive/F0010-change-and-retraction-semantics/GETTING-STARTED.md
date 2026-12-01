# F0010 — Getting Started

Phase A approved 2026-11-29 (`approve-phase-a`); Phase B approved 2026-11-29 (`approve-phase-b`) — no F0010 runtime implementation exists.

## Planning resume

`NEBULA_PRODUCT_ROOT`: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. Run `2026-11-29-010bdb00`, action plan, phase A+B, mode new. Keep this run ID.

From `/home/gajap/uSandbox/repos/nebula/nebula-agents`:

```bash
python3 agents/scripts/resume-brief.py --product-root /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain --run-id 2026-11-29-010bdb00
```

Read the [PRD](PRD.md), [STATUS](STATUS.md), the six stories and the run's gate-decisions.

## Carry-ins and gotchas

- ADR-0078 D8 guard (`brain_temporal/commit.py`, `_guard`) applies regardless of reason today; the amendment is reason-aware (A1).
- `split` is server-assigned for remainders; end revisions are not successions.
- Shipped reasons are in `brain_domain.facts.ChangeReason` and `canonical-commit-request.schema.json`; keep both and the DB enum in agreement.
- `canonical_fact_change.from_version_id` is nullable (F0009 migration 0016).
- ADR-0043 stays Proposed until F0026; do not mark it accepted here.
- Read the [assembly plan](feature-assembly-plan.md), proposed [ADR-0083](../../../architecture/decisions/ADR-0083-reason-aware-change-semantics-and-lifecycle-events.md) and [contract inventory](contract-inventory.yaml). Migration 0019 follows head 0018; rebase at feature G0.
- Retraction successor copies the predecessor range, basis and attestation; the start-basis guard does not apply to it.
- Run the independent plan-review action before implementation.
