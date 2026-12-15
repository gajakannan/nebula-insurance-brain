# F0013 Coverage Report — run 2026-12-13-bc44f6c0

- Reviewer: Claude / Quality Engineer
- Date: 2026-12-13

## Coverage Target And Actual Per Layer

The floor is read from the active contract's `coverage_min_pct` (80) by the reproducible calculation. The calculation covers changed executable lines from base `85d19c2` to head `1de6d09`. The raw result records that commit (CR-R5).

| Layer | Covered / changed executable | Percent |
|---|---:|---:|
| Authored source (engine + scripts) | 51 / 51 | 100.0% |
| Generated source | 0 / 0 | n/a |
| All | 51 / 51 | 100.0% |

| File | Changed executable | Covered | Missed |
|---|---:|---:|---|
| `engine/packages/brain-factslots/src/brain_factslots/answers.py` | 5 | 5 | — |
| `engine/packages/brain-ontology/src/brain_ontology/compiler.py` | 1 | 1 | — |
| `engine/packages/brain-domain/src/brain_domain/fact_values.py` | 0 (docstring only) | 0 | — |
| `scripts/validation/build_insurance_gl_examples.py` | 6 | 6 | — |
| `scripts/validation/insurance_gl_examples.py` | 32 | 32 | — (the failure branches are now exercised by the CR-R3 test) |
| `scripts/validation/rdf_values.py` | 6 | 6 | — |
| `scripts/validation/validate_semantic_rdf.py` | 1 | 1 | — |

No changed source is unmeasured. `scripts/contracts/installed_probe.py` executes only in the offline installed environment, where the checkout and coverage are absent by design. It is listed under `out_of_process_sources` with its execution evidence (`artifacts/g2-installed-probe.txt`, output field `iso4217_minor_units: 178`) and is never counted as covered.

## Raw Artifact Paths

- `artifacts/coverage/changed-lines.json`, `changed-lines-summary.txt`: the result
- `artifacts/coverage/compute-changed-coverage.py`: the calculation, copied from run `2026-12-11-b713d54f` and extended only with the explicit `--out-of-process` listing
- `artifacts/coverage/engine-full.json` and `artifacts/coverage/engine-full.xml` (engine run, keys relative to `engine/`), plus `artifacts/coverage/engine-full.repo-paths.json` and `artifacts/coverage/engine-restore-retry.repo-paths.json` (copies with the `engine/` prefix added); `artifacts/coverage/engine-restore-retry.json`, `artifacts/coverage/scripts-validation.json`, `artifacts/coverage/scripts-contracts.json`

## Feature-Scoped Notes

This report supersedes run `2026-12-11-b713d54f`'s coverage report for the merged tree. That report described the tree before PR #85, and its replacement was recorded only in maintenance evidence (FR-QE-04). The prior package is left untouched; this run supersedes it at G8.

## Waiver Block

None.

## Result

PASS.
