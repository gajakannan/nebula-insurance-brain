# Artifact Trace — F0018 plan run 2026-12-28-75fa138e

## Inputs read

- Plan-review `2026-12-28-667ff1ed` report; F0018 design package; F0011 GETTING-STARTED (released identity rule), S0001 AC1/AC2, `scripts/contracts/sources.yaml` and `generate.py`; `brain_api/schemas/facts.py`.

## Changed

- Feature folder: commit-design.md, commit-api-design.yaml, contract-inventory.yaml, contract-examples.json (8 cases added, 42 total), feature-assembly-plan.md, worked-examples.md, STATUS.md, README.md, GETTING-STARTED.md.
- `planning-mds/schemas/canonical-commit-request-v2.schema.json`: replaces the feature-folder design copy of the request schema.
- Shared: BLUEPRINT.md F0018 entry, architecture/feature-assembly-plan.md, examples/README.md.
- KG source: features/F0018.yaml, nodes/schemas/schemas.yaml. Generated files only through compile.py and validate.py.

## Checks beyond the gates

- Version 1 and version 2 differ in validation only by the optional `basis` and `evidence_refs` minItems 1 to 0. All 7 valid version 1 cases among the 17 request cases in `scripts/contracts/cases.json` are valid under version 2.
- 42 of 42 contract examples match their expected validity.
- `scripts/contracts/generate.py --check` passes with this plan in place (Python 3.14.4, as in CI).
- In a scratch copy, the planned migration was applied (ten new source rows plus the API design) and the generator's build step succeeded, including its model checks against the existing cases. New version 2 conformance cases, AJV and runtime tests belong to the feature action.

## Dependencies

- F0002, F0007–F0011 are archived prerequisites; approvals were checked by plan-review `2026-12-28-667ff1ed` PR2. F0011 is the governing contract for CR-001.
