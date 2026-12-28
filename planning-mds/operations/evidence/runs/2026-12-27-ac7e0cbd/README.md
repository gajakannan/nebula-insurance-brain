# F0018 plan run 2026-12-27-ac7e0cbd

**Action:** plan; **Phase:** A+B; **Mode:** new; **Scope:** base-run-only
**NEBULA_PRODUCT_ROOT:** `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
**Publication status:** [evidence-manifest.json](evidence-manifest.json) is authoritative; [gate-state.json](gate-state.json) records operation completion.

Both planning phases have explicit operator approval: `approve-phase-a` and `approve-phase-b` (2026-12-27). The operator reaffirmed both Phase A requirements: explicit authorized source-family attestation, and a matching approved source-authority policy before referred acceptance with no ordinary-reviewer override. G1–G4 and all seven G5 pre-approval checks passed before architecture approval. The attested G5 post-approval operations regenerate/check the KG and publish the manifest last; no manual approval state is assigned.

## Approved artifacts

- [PRD](../../../../features/F0018-canonical-commit-service-and-action-authorization/PRD.md) — ten stories/70 ACs; six reused personas, no new UI.
- [Assembly plan](../../../../features/F0018-canonical-commit-service-and-action-authorization/feature-assembly-plan.md) — six build steps, service/mutation/path/AC-proof mapping.
- [Commit design](../../../../features/F0018-canonical-commit-service-and-action-authorization/commit-design.md) and [database boundaries](../../../../features/F0018-canonical-commit-service-and-action-authorization/database-boundaries.md) — exact operator/current-authority/retry/referral/event/dependency/lifecycle interfaces; 65-table existing inventory and proposed 0021/0022 cutover.
- [Contract inventory](../../../../features/F0018-canonical-commit-service-and-action-authorization/contract-inventory.yaml) — eight new design schemas, 23 structural cases, API design 0.9.0 and AsyncAPI event contract.
- [gate-decisions.md](gate-decisions.md), [action-context.md](action-context.md), [artifact-trace.md](artifact-trace.md), [commands.log](commands.log), [lifecycle-gates.log](lifecycle-gates.log) — approvals, reconciliations, dependency references and exact execution evidence.

## Validation and implementation boundaries

Required pre-approval G5 checks passed. Schema/example/path/API checks pass; the API checker retains 21 baseline warnings on unchanged surfaces. Final post-approval compile/coverage/reproducibility/plain-KG/tracker results and publication are recorded in the journal/manifest and command log. Every story remains Not Started. Actual runtime tests, F0011 installed-bundle conformance, migrations, role provisioning and production policy release approval are later feature-action obligations. Proposed ADR-0086 still requires runtime proof and separate acceptance.

A fresh independent plan-review precedes feature G0. Runtime-role/bootstrap cutover is the main implementation risk and has mandatory actual-role/migration/startup/rollback proof obligations. F0065 rework and F0026 production isolation/purge/restore qualification remain separately governed. No feature evidence package, role report or latest-run pointer is created by plan.

## Resume

```bash
python3 agents/scripts/resume-brief.py --product-root /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain --run-id 2026-12-27-ac7e0cbd --workstate /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/.kg-state/workstate/2026-12-27-ac7e0cbd.yaml
```

Reload product context. Reuse the recorded absolute root/run identity; do not create a new run if final publication is interrupted.
