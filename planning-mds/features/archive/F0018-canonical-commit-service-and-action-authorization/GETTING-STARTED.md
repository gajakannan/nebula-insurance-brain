# F0018 — Getting started

**Status:** Phase A approved (run `2026-12-27-ac7e0cbd`); Phase B amended by run `2026-12-28-1668e166`, re-approved by operator `approve-phase-b` on 2026-12-28, and by run `2026-12-28-75fa138e`, re-approved by operator `approve-phase-b` on 2026-12-28. Implemented in feature run `2026-12-28-90eafada`, which is not yet reviewed or approved.

## Planning entry

Start from the sibling `nebula-agents` framework. Canonical product input:

```text
NEBULA_PRODUCT_ROOT=/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
```

Pass that absolute path explicitly to every product-aware framework script. Resume the same run with:

```bash
python3 agents/scripts/resume-brief.py --product-root /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain --run-id 2026-12-28-75fa138e
python3 agents/scripts/project_context.py --product-root /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain --action plan
```

Read [PRD](PRD.md), [personas](personas.md), [acceptance checklist](acceptance-criteria-checklist.md) and [STATUS](STATUS.md). Q1/Q2 are confirmed: explicit authorized operator source attestation and a matching approved policy before referred acceptance, without ordinary-review override. Phase A token `approve-phase-a` is recorded; Phase B token `approve-phase-b` is recorded (2026-12-27). Architecture files/commands are supplied in the approved assembly plan, commit design and database boundaries.

## Existing carry-ins

- F0002 current authorization and durable decisions; F0007 slot/answer identity; F0008 close-only time/attestation; F0009 correction lineage; F0010 accepted change/lifecycle vocabulary; F0011 offline contract delivery.
- SEC-F8-02 requires actual non-superuser/non-owner runtime roles and RLS proofs; do not treat an administrative connection test as that evidence.
- Review annotation never automatically commits truth. F0014 document kind is not authenticated source authority.
- F0065 assessment and its plan rework remain separate; F0034 implements AGE later; F0026 owns full delete/restore qualification.

## Build-entry obligations

After explicit Phase A/B approvals, run a fresh independent plan-review. Before code edits, execute the required KG hint/blast receiving checks. Feature implementation owns migrations, runtime configuration, regenerated contract bundles, proof fixtures, test commands, required signoffs and completion evidence. No feature evidence package or latest-run pointer is created during this plan.

## Phase B build handoff

Read feature-assembly-plan.md, commit-design.md, database-boundaries.md and contract-inventory.yaml as one design. All proposed runtime paths/tests and migrations 0021/0022 belong to the later feature action. Preserve the approved temporal algorithm; do not use administrative connections as actual-role proof, trust a tenant GUC, silently backfill source authority, enable absent assessment/graph producers, or accept a review as canonical authority. The AI Engineer owns the `neuron/` worker changes (step 5b), and Security must pass the isolation design before 0022 code (step 5c). In the original run, G4 passed and the operator approved Phase B after green G5 exit validation. The gate journal and manifest record the prescribed final coverage/KG refresh and publication; no runtime migration or deployment occurs in plan.

## Working with the implementation

| Concern | Path |
|---|---|
| Commit rules, policy, delivery, lifecycle | `engine/packages/brain-commits/` |
| Persistence and database scope | `engine/packages/brain-persistence/src/brain_persistence/{commits,commit_delivery,guarded,runtime_scope}.py` |
| Migrations | `engine/migrations/versions/0021_f0018_commit_governance.py`, `0022_f0018_runtime_isolation.py` |
| Outbox process and worker identity | `engine/apps/worker/src/brain_worker/{outbox_projector,identity}.py` |
| Operating steps | `docker/runtime-roles-runbook.md` |

Every process needs two database logins, a data login and its issuer; there is no default database URL. For local use, migrate to head, then run `scripts/dev/enable_local_logins.py`. The runbook gives the order.

```bash
# PostgreSQL proofs; the administrator URL creates and drops its own databases
export BRAIN_MIGRATION_ADMIN_URL=postgresql://<admin>@localhost:5432/<database>
uv run --project engine pytest -c engine/pyproject.toml engine/tests/integration/test_f0018_commits.py engine/tests/security/test_f0018_runtime_roles.py
```

## Notes for operators and readers of the data

- **Audit times:** when a row has `payload.database_time`, use it and not only `occurred_at`. The database sets it when the time given by the process is more than 300 seconds off. Session events carry no such mark (SEC-F18-13).
- **Local Compose database:** `docker-compose.yml` publishes port 5432 on all interfaces with a well-known superuser password. Never use it for a shared database (SEC-F18-08).
- **Shared database:** apply 0021 and 0022 only under the five conditions in the run's `security-review-report.md`, section "Statement on migration 0022".
