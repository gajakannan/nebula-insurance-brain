# Legacy pilot slot-type inventory — F0013 S0004 AC7

Feature run `2026-12-11-b713d54f`. These are mapping recommendations for future migration/profile consumers. No legacy row is backfilled, assigned a fabricated release, or rewritten by F0013.

| Legacy `slot_type` | GL predicate / qualifiers | Disposition |
|---|---|---|
| `each_occurrence_limit` | `gl:limit@v1`, `basis=insurance.limit-basis.each-occurrence` | Map only when a future consumer has the coverage, exact release and source provenance; F0013 performs no conversion. |
| `general_aggregate_limit` | `gl:limit@v1`, `basis=insurance.limit-basis.general-aggregate` | Same future-consumer conditions; distinct basis means a different slot. |
| `limit` | Unmapped | Basis is undetermined. Do not infer it from an amount or generic slot label. |

The inventory carries forward the F0012 inventory and is confirmed by the current source scan in this run's `artifacts/retrieval/legacy-type-source-scan.txt`. Examples include `brain_testing/fixtures.py`, the pilot SQL fixtures, persistence/domain tests, the existing pilot extraction profile and frozen qualification expectations. This feature changes none of those historic producers or frozen fixtures.

Observed preservation proof belongs to `test_gl_install_is_atomic_idempotent_and_reuses_foundation` in `engine/tests/integration/test_f0013_gl_release.py`: it seeds all three legacy values, snapshots the entire rows, installs the composed release and verifies byte-equivalent fresh-session row output and unchanged canonical counts. Its executed outcome is recorded in the feature test-execution report, never inferred from this inventory.
