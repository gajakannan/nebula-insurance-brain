# F0018 — Getting started

**Status:** Phase A approved (run `2026-12-27-ac7e0cbd`); Phase B amended by run `2026-12-28-1668e166`, re-approved by operator `approve-phase-b` on 2026-12-28, and by run `2026-12-28-75fa138e`, re-approved by operator `approve-phase-b` on 2026-12-28. No implementation is delivered here. A fresh plan-review precedes the feature action.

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
