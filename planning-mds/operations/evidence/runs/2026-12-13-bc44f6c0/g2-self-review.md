# F0013 G2 Self-Review — run 2026-12-13-bc44f6c0

- Reviewer: Claude / Quality Engineer (orchestrating self-review)
- Date: 2026-12-13
- Head: `1de6d09` (base `85d19c2`); earlier proved heads `c7faf0c`, `737f69e` and `7ba736c` are kept under `artifacts/head-*/`

## Scope Review

The changed source is limited to the remediation items RM-02 to RM-09 in the assembly plan (`git diff --stat 85d19c2 1de6d09`, outside evidence and generated KG): 2 engine source files, 1 docstring, 7 test and fixture files, 4 teaching-validator files (1 new), 1 probe, 2 workflows, the Dockerfile, its README and the new lock, ADR-0084, the plan, STATUS, the design-YAML headers, and the KG shards with their compiled projections. RM-01 (tag) is outside the diff. RM-12 (framework) is on a separate nebula-agents branch.

## Validation Evidence

`test-execution-report.md`, `coverage-report.md`, `deployability-check.md`, `artifacts/test-results/ac-proof-map.json`, the security scans (`artifacts/security/`), and the KG checks (`artifacts/build-kg-*.txt`).

## Implementation Risks

- RM-02 widens two guards beyond F0013's own names. In shipped data exactly the three GL money predicates match the money-with-basis key, and no module other than insurance-core and general-liability is composed on foundation, so behaviour is unchanged. Both releases recompile byte-identically and the full suite passes. The semantic change is recorded in ADR-0084 (Amended).
- CI changes (SHA pins, permissions, credentials) are proven only by local parsing and pin checks until the branch CI runs.

## Remaining Gates

G3 code and security reviews, re-run on `7ba736c` (the final `1de6d09` delta is CI-only, CR-R8); G4 operator approval, including the ADR-0084 acceptance decision; G5–G8.

## Result

PASS.

## Acceptance Criteria Review

46 of 46 PASS on the committed head; see `test-plan.md` for the eight entries this run changed.
