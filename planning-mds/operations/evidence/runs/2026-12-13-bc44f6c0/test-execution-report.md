# F0013 Test Execution Report — run 2026-12-13-bc44f6c0

- Reviewer: Claude / Quality Engineer
- Date: 2026-12-13
- Runtime: images `brain-f0013-{engine,semantic,node,neuron}-head:2026-12-13-bc44f6c0`, built from `git archive` of the final head `1de6d09` (`artifacts/g2-image-*.txt`). The full engine suite ran on the `7ba736c` engine image (see Head History). The G1 preflight `g1-runtime-preflight.md` came first.

## Commands Executed

Every command is in `commands.log` and has a matching `artifacts/g2-*.txt` output.

## Pass/Fail Counts

| Suite | Tests | Failed | Skipped | Raw artifact |
|---|---:|---:|---:|---|
| Full engine suite (cold head image, PostgreSQL) | 2454 | 3 (runtime-blocked, see retry) | 0 | `artifacts/test-results/engine-full.xml` |
| Restore cases re-run unchanged on the host (Docker CLI available) | 3 | 0 | 0 | `artifacts/test-results/engine-restore-retry.xml` |
| F0013 module + RDF + examples (semantic image) | 99 | 0 | 0 | `artifacts/contracts/f0013-semantic.xml` |
| scripts/validation | 128 | 0 | 0 | `artifacts/test-results/scripts-validation.xml` |
| scripts/contracts | 21 | 0 | 0 | `artifacts/test-results/scripts-contracts.xml` |
| Contracts unit + OpenAPI + install | 716 | 0 | 0 | `artifacts/contracts/unit-and-install.xml` |
| F0013 PostgreSQL dynamic suite (`BRAIN_REQUIRE_POSTGRES=1`) | 23 | 0 | 0 | `artifacts/security/dynamic-gl.xml` |
| Cross-consumer conformance | 604 cases / 1812 results | 0 | 0 | `artifacts/contracts/conformance.json`, `ajv-results.json` |
| Installed wheel + sdist probe (network none, checkout absent) | 2 installs | 0 | — | `artifacts/contracts/installed-distribution-results.json` |
| Neuron shared bundle | 8 | 0 | 0 | `artifacts/g2-neuron-shared-bundle.txt` |
| `compile --check` foundation and insurance-gl, plus host Python 3.13 | pass | — | — | `artifacts/g2-compile-check-*.txt`, `artifacts/build-host-py313-recompile.txt` |
| Strict semantic RDF gate | 0 findings | — | — | `artifacts/g2-semantic-rdf-require.txt` |

Final engine result: 2454 of 2454 passing (2451 in the cold image plus the 3 runtime-blocked cases passing on the unchanged retry).

## Skipped Tests And Rationale

None in any required suite. The CI guard proof (`artifacts/g2-pg-required-*.txt`) shows one skip by design, with the flag unset, as the control case.

## Raw Test Artifact Paths

`artifacts/test-results/`, `artifacts/contracts/`, `artifacts/security/dynamic-gl.xml`, `artifacts/coverage/`.

## Failed / Retried Command History

| Command | First result | Classification | Retry |
|---|---|---|---|
| Full engine suite | 3 failed: `test_content_restore_v2[1,2]`, `test_job_event_reason_migration::test_backup_and_isolated_restore...` with `docker: command not found` inside the validation image | runtime-blocked (the image has no Docker CLI) | Same three tests, no code change, run on the host: 3 passed |
| `g2-scripts-suite` (combined scripts suites) | 7 failed: async tests "not natively supported" | invocation error (the `scripts/contracts` tests need `-c engine/pyproject.toml`, as in CI) | Split into the CI invocations: 127 + 21 passed; combined outputs removed, log kept |
| Two G1 probes | exit 127 | shell quoting | Re-run unchanged through a function: pass |
| `engine/tests/integration/test_f0013_gl_release.py` during build | 1 failed (AC6 audit assertion expected one audit row per decision) | test defect in the new assertion; each decision has two rows (the authorization decision and the operation record) | Assertion corrected before commit; 23 passed |
| Full engine suite on `737f69e` | 4 failed: the 3 runtime-blocked restore cases, plus `test_gl_review_activation_concurrency_and_rollback_preserve_slot_pin` | test defect: my CR-R2 change compared `operation_outcome` with the command result, which the store keeps in `reason_code` | Fixed in `7ba736c` (all three fields asserted); 23 passed, then the full suite: 2451 + 3 on retry |

## Frontend Test Notes

`frontend_in_scope=true`, with no UI change in this run. Frontend contract delivery was re-proved on the head node image: `contracts:test` passed, 604 AJV cases with 0 failures, and the frozen-lockfile install succeeded. See `frontend-contract-review.md`.

## AC Coverage Result

46 of 46 ACs PASS (`artifacts/test-results/ac-proof-map.json`; each node checked against the JUnit output above).

## Result

PASS.

## Head History

G2 was proved three times as the reviewed head moved. Each superseded proof set is kept under `artifacts/head-<sha>/`:
- `c7faf0c`: first full proof. G3 reviewed it and raised CR-R1..R7 and SEC-R6/R9/R10 (all low).
- `737f69e`: fixes for those findings. The full suite failed 1 F0013 test, because my CR-R2 assertion expected the wrong stored field. Kept as `artifacts/head-737f69e/`.
- `7ba736c`: corrected assertion. The full engine suite ran on this cold image: 2451 passed, plus the 3 runtime-blocked restore cases that pass on the host retry.
- `1de6d09` (final `head_ref`): wraps two CI lines (CR-R8). It differs from `7ba736c` only in `.github/workflows/ci-gates.yml` and the generated `coverage-report.yaml`, which no test reads. Every other proof (contracts, semantic, scripts, dynamic, guard, scans, restore retry, coverage) was re-run on images built from `1de6d09`.

