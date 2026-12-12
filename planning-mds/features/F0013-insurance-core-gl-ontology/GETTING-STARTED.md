# F0013 — Getting Started

Implementation guide for the feature action. Planning state: plan run `2026-12-11-f7db6927` (A+B, new); Phase A approved 2026-12-12; Phase B approved 2026-12-12 (`approve-phase-b`) and re-approved in rework run `2026-12-11-55bce0f4`. Put the basis check in `FactAnswerPolicy` (ADR-0084 D3).

## Planning resume

Canonical `NEBULA_PRODUCT_ROOT`: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain` (environment selection normalized at setup). Keep run ID `2026-12-11-f7db6927` across sessions, and pass `--feature F0013` to every `run-gate.py` call.

From `/home/gajap/uSandbox/repos/nebula/nebula-agents`:

```bash
python3 agents/scripts/resume-brief.py --product-root /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain --run-id 2026-12-11-f7db6927
python3 agents/scripts/project_context.py --product-root /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain --action plan
```

Read the [PRD](PRD.md), [STATUS](STATUS.md), the seven stories, the [assembly plan](feature-assembly-plan.md), proposed [ADR-0084](../../architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md), the two module designs and the run's gate decisions. Run the independent plan-review action before implementation.

## Reproduce the plan-time trial compile

From the product root, write a scratch release request listing `ontology/modules/foundation/module.yaml` and the two design files (absolute paths), with `changes: [ontology/modules/foundation/changes.yaml]` and `predecessor: ontology/releases/foundation/1`, outside `ontology/releases/`. Then:

```bash
cd engine
.venv/bin/python -m brain_ontology.cli --root .. compile <scratch>/release.yaml
.venv/bin/python -m brain_ontology.cli --root .. compile --check <scratch>/release.yaml
```

Expect `status: pass` both times, 40 predicates and full projection coverage.

## Carry-ins and gotchas

- Datatype ranges must be `xsd:*` (authoring v1); money, identifier and name carriers export as `xsd:string`.
- `insurance-core`'s digest is pinned inside `general-liability`'s dependency. Regenerate the GL dependency whenever insurance-core content changes.
- Adding `qualifiers` must not change foundation@1's normalized form. Run `compile --check ontology/releases/foundation/1/release.yaml` after Step 1.
- `QUALIFIER_CODE_UNKNOWN` resolves code values from the slot's recorded release, never the active release (ADR-0081 D6).
- Edit `records.json`, never generated Cedar Bridge snapshots. Refresh digests and coverage after the final edit (commercial P&C handoff).
- KG wildcard bindings resolve only git-tracked files. `git add` new planning and ontology files before `validate.py --write-coverage-report`.
- No GPU, parse or model call is needed.
