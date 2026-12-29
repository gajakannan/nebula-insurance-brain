# G0 Assembly Plan Validation — F0018 (clean)

- Run: `2026-12-28-90eafada` (rerun_of: none)
- Canonical NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain` (source: environment)
- Product base: `main` at `e85b165`
- Reviewer: Claude / Architect
- Review date: 2026-12-28
- Role: Architect
- Verdict: PASS

## Decision

PASS. The approved Phase B [assembly plan](../../../features/F0018-canonical-commit-service-and-action-authorization/feature-assembly-plan.md) exists and was reconciled, not overwritten. Its entry condition is met: plan-review `2026-12-28-0a3132af` is READY with 0 Critical, 0 High, 0 Medium and 0 Low findings.

## Checks against the code

| Check | Result |
|---|---|
| Files the plan modifies | All exist |
| Files the plan creates | None exists yet |
| Migration head | `0020_f0014_document_profiles.py`; 0021 and 0022 are free |
| Table inventory | 65 planned, 65 defined in models and migrations, no difference |
| Request v1 digest | `fd45ed92…3285`, equal to the pinned value |
| Connection owners | One owner missing from the plan (R21) |
| KG hint and blast | Run for the facts route, authorization facade, temporal commit service and persistence adapter before any edit |

## Reconciliations added

| Item | Plan | As found | Correction |
|---|---|---|---|
| R21 | Connection inventory is complete | `scripts/contracts/check_stored_fact_versions.py` opens its own engine | Classified as offline administration, owner DevOps |
| R22 | Update all existing tests and callers | 20 test files and `seed_restore_drill_fixture.py` call the service or route | Moved in the same change as the required proof argument |
| R23 | Current head 0020 | The Compose database is at 0019 | Proofs use owned databases; the shared database is not changed |
| R24 | 0022 creates the runtime roles | Roles are cluster-wide and tests share one cluster | Create if absent, refuse wrong flags, never drop |

The ten stories, 70 ACs, contracts and ADR-0086 decisions are unchanged.

## Checklist (Step 0.5)

- [x] **Scope split matches the stories.** Steps 1–6 cover S0001–S0010, and the proof map assigns all 70 ACs.
- [x] **Agent dependencies identified.** 1 → 2 → 3 → 4 → 5a → 5b → 5c → 6. Step 5b needs the 5a interface.
- [x] **Integration checkpoints feasible.** Each step has a PostgreSQL checkpoint.
- [x] **No missing or conflicting artifact ownership.** `neuron/**` belongs to the AI Engineer; R21 closes the one unowned connection.
- [x] **Required Signoff Roles matrix** in `STATUS.md` is confirmed: Quality Engineer, Code Reviewer, Security Reviewer, DevOps and Architect, all Yes for every story.

## Hard stop carried forward

Migration 0022 and step 5c may not start until an independent Security reviewer records PASS on the scope-ticket issuer, guard functions, dispatch and provisioning design (`authorization-review.md`, F0018 section).

## Risks

- **Scale.** Ten stories exceed the action's 2–5 day guideline. Phase B approved them as one feature.
- **0022 cutover.** It changes every database connection in the API, worker and neuron runtimes.
- **Behavior change at cutover.** A commit body without `basis` becomes a 202 referral, so many existing tests change with it.
