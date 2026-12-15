# F0013 — Getting Started

Implementation guide for the feature action. Planning state: plan run `2026-12-11-f7db6927` (A+B, new); Phase A approved 2026-12-12; Phase B approved 2026-12-12 (`approve-phase-b`) and re-approved in rework run `2026-12-11-55bce0f4`. Put the basis check in `FactAnswerPolicy` (ADR-0084 D3).

## Feature run resume

Canonical `NEBULA_PRODUCT_ROOT`: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain` (environment selection normalized at setup). Keep feature run ID `2026-12-11-b713d54f` across sessions, and pass `--feature F0013` to every `run-gate.py` call. The prerequisite independent plan-review run `2026-12-11-20ef65d0` is READY. Feature G0/G1 passed; implementation, reviews and G4 operator approval are complete (feature run `2026-12-11-b713d54f`, re-proved and superseded by drift-reconcile run `2026-12-13-bc44f6c0`). The feature is Done and archived.

From `/home/gajap/uSandbox/repos/nebula/nebula-agents`:

```bash
python3 agents/scripts/resume-brief.py --product-root /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain --run-id 2026-12-11-b713d54f
python3 agents/scripts/project_context.py --product-root /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain --action feature
```

Read the [PRD](PRD.md), [STATUS](STATUS.md), the seven stories, the [assembly plan](feature-assembly-plan.md), [ADR-0084] (Accepted 2026-12-14)(../../../architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md), the two module designs and the run's gate decisions. Use the recorded feature run rather than restarting planning or minting another feature run.

## Implementation files and verification

- Runtime modules: `ontology/modules/insurance-core/` and `ontology/modules/general-liability/`; composed release request and generated outputs: `ontology/releases/insurance-gl/1/`. The committed `foundation/1` release remains the compatibility baseline.
- Qualifier declaration and compilation: `brain_ontology/authoring.py` and `compiler.py` in `engine/packages/brain-ontology/`.
- Recorded-release qualifier contracts: `brain_factslots/predicates.py` and `brain_persistence/ontology_releases.py`. `QualifierSpec.allowed_codes` is derived runtime metadata; authored qualifiers retain only the approved name/type/required/code-of-or-range fields.
- Slot identity and answer checks: `brain_factslots/resolution.py`, `ports.py`, `answers.py`, and `brain_persistence/fact_slots.py`. `StoredSlot.qualifiers` reloads authoritative rows. The money basis check is at `FactAnswerPolicy.canonical_value`, after `parse_answer`, before any version write.
- The GL-only negative/minor-unit check uses the packaged `brain_domain/data/iso4217-minor-units-2026-09-17.json` snapshot. It does not change generic/static money or the existing currency alphabetic allowlist. `null` minor units means no declared scale bound; exact canonical decimal strings are checked without rounding.
- Developer proofs: `engine/packages/brain-factslots/tests/test_f0013_qualifiers.py`, `engine/packages/brain-ontology/tests/test_f0013_qualifier_authoring.py`, and `test_f0013_modules.py`. PostgreSQL/API proofs: `engine/tests/integration/test_f0013_gl_release.py`. F0011 shared structural cases and exact branch witnesses: `scripts/contracts/cases.json` and `case-behavior-map.json`.

Run stack-specific checks in the application runtime after the [recorded preflight](../../../operations/evidence/runs/2026-12-11-b713d54f/g1-runtime-preflight.md). The verified engine image is `brain-f0013-engine:2026-12-11-b713d54f`; bind the canonical product root at `/app/brain`. PostgreSQL/API tests use the isolated test-database configuration described in the run evidence; no production activation is part of this feature. Backend developer results are recorded in [the backend self-review](../../../operations/evidence/runs/2026-12-11-b713d54f/artifacts/backend-self-review.md); final acceptance, coverage, review and approval are owned by the feature gates.

## Historical plan-time trial compile

The planning run used a scratch release request listing `ontology/modules/foundation/module.yaml` and the two design files (absolute paths), with `changes: [ontology/modules/foundation/changes.yaml]` and `predecessor: ontology/releases/foundation/1`, outside `ontology/releases/`. Its historical host command was:

```bash
cd engine
.venv/bin/python -m brain_ontology.cli --root .. compile <scratch>/release.yaml
.venv/bin/python -m brain_ontology.cli --root .. compile --check <scratch>/release.yaml
```

That trial reported `status: pass` both times, 40 predicates and full projection coverage. Current feature verification compiles the committed `insurance-gl/1` request in the application container and checks byte reproduction; use the current run evidence for those commands/results.

## Carry-ins and gotchas

- Datatype ranges must be `xsd:*` (authoring v1); money, identifier and name carriers export as `xsd:string`.
- `insurance-core`'s digest is pinned inside `general-liability`'s dependency. Regenerate the GL dependency whenever insurance-core content changes.
- Adding `qualifiers` must not change foundation@1's normalized form. Run `compile --check ontology/releases/foundation/1/release.yaml` after Step 1.
- `QUALIFIER_CODE_UNKNOWN` resolves code values from the slot's recorded release, never the active release (ADR-0081 D6).
- Edit `records.json`, never generated Cedar Bridge snapshots. Refresh digests and coverage after the final edit (commercial P&C handoff).
- KG wildcard bindings resolve only git-tracked files. `git add` new planning and ontology files before `validate.py --write-coverage-report`.
- No GPU, parse or model call is needed.
