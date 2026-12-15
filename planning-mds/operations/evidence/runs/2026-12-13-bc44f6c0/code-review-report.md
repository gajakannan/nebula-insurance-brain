# Code Review Report — F0013-insurance-core-gl-ontology run 2026-12-13-bc44f6c0

- Reviewer: Claude / independent Code Reviewer. I did not write this code.
- Date: 2026-12-14
- Gate: G3 of the feature drift-reconcile run `2026-12-13-bc44f6c0` (rerun of `2026-12-11-b713d54f`).
- **Reviewed head: `1de6d090e6f459a0c67c395615bf5ff806249da6`**, the final `scm.head_ref`. Base: `85d19c2`, the PR #85 merge on `main`.
- Review passes:
  - **Pass 1:** the full remediation delta `85d19c2..c7faf0c`.
  - **Pass 2 (re-review):** `c7faf0c..7ba736c`. It has two commits:
    - `737f69e` addresses CR-R1, R2, R3, R4 and R7, plus SEC-R6 and SEC-R9.
    - `7ba736c` corrects the CR-R2 assertion.
  - **Pass 3 (CI-only):** `7ba736c..1de6d09`, commit `1de6d09` (CR-R8). It changes only `.github/workflows/ci-gates.yml` and the generated `planning-mds/knowledge-graph/coverage-report.yaml`.
  - All code was re-reviewed at `7ba736c`. Pass 3 adds the CI-only delta, and this verdict covers the full `85d19c2..1de6d09`.
- Worktree check: before each pass's scans and reruns, `git diff <head> -- . ':(exclude)planning-mds/operations/evidence'` was empty.
- Changed paths: 30 outside the knowledge graph, the same set as at `c7faf0c`. The later commits touch only paths already in that set.
- Manifest: `evidence-manifest.json` `scm.head_ref` is `1de6d09`, which matches the reviewed head.

## Reviewed Files

The canonical changed set comes from `git diff --name-only 85d19c2 1de6d09 -- . ':(exclude)planning-mds/operations/evidence' ':(exclude)planning-mds/knowledge-graph'`. It lists 30 paths, which matches `artifacts/diffs/changed-files.txt`. I read every hunk.

**Engine source (RM-02, RM-08)**
- `engine/packages/brain-factslots/src/brain_factslots/answers.py`: basis-qualified money guard, generalised.
- `engine/packages/brain-ontology/src/brain_ontology/compiler.py`: foundation-reuse guard, generalised.
- `engine/packages/brain-domain/src/brain_domain/fact_values.py`: docstring only.
- `scripts/contracts/installed_probe.py`

**Engine tests (RM-02, RM-04, RM-06, SEC-R6)**
- `engine/packages/brain-factslots/tests/test_f0013_qualifiers.py`
- `engine/packages/brain-ontology/tests/test_f0013_modules.py`
- `engine/tests/integration/test_f0013_gl_release.py`
- `engine/tests/integration/conftest.py`
- `engine/tests/fixtures/assertions/harness.py`

**Teaching validators (RM-05, RM-04)**
- `scripts/validation/build_insurance_gl_examples.py`
- `scripts/validation/insurance_gl_examples.py`
- `scripts/validation/rdf_values.py`
- `scripts/validation/validate_semantic_rdf.py`
- `scripts/validation/tests/test_f0013_examples.py`

**CI and containers (RM-06, RM-07, SEC-R9)**
- `.github/workflows/ci-gates.yml`
- `.github/workflows/kg-reproducibility.yml`
- `docker/contracts/Dockerfile`
- `docker/contracts/README.md`
- `docker/contracts/semantic-rdf-requirements.txt`

**Planning and KG source (RM-03, RM-09)**: read for consistency with the code.
- `planning-mds/architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md`
- In `planning-mds/features/archive/F0013-insurance-core-gl-ontology/`: `STATUS.md`, `feature-assembly-plan.md`, and both `*-module-design.yaml` files.
- `planning-mds/kg-source/bindings/{commercial-pc-example,f0007-planning,f0011-planning,f0013}.yaml`
- `planning-mds/kg-source/features/F0013.yaml`
- `planning-mds/kg-source/nodes/adrs/adrs.yaml`

**Re-review delta `c7faf0c..7ba736c`**: 8 files, 48 additions and 18 deletions.
- `.github/workflows/ci-gates.yml`
- `docker/contracts/Dockerfile`
- `docker/contracts/semantic-rdf-requirements.txt`
- `engine/tests/integration/conftest.py`
- `engine/tests/integration/test_f0013_gl_release.py`
- `scripts/validation/build_insurance_gl_examples.py`
- `scripts/validation/insurance_gl_examples.py`
- `scripts/validation/tests/test_f0013_examples.py`

**Pass 3 delta `7ba736c..1de6d09`**: 2 files.
- `.github/workflows/ci-gates.yml`: the host recompile step becomes a `for release in foundation insurance-gl` loop with a `\` continuation.
- `planning-mds/knowledge-graph/coverage-report.yaml`: a generated projection, outside this review's scope.

**FR-CR-01: the PR #85 delta (commit `ab8626eb`), as it stands at head**
- `engine/packages/brain-ontology/src/brain_ontology/authoring.py:398-406`
- `engine/packages/brain-persistence/src/brain_persistence/ontology_releases.py:414-428`
- `.github/workflows/ci-gates.yml`: the product checkout's `fetch-depth: 0`.
- `scripts/dev/check_pins.py` and `scripts/validation/tests/test_check_pins.py`, compared with `git diff 311c851 85d19c2`.
- Neither commit `737f69e` nor `7ba736c` touches these files.

## Validation Artifacts

### Produced by this review, in this run folder

**Pass 1 (head `c7faf0c`)**
- `artifacts/review-code-quality.txt`: the framework quality scan, run on directories.
  - It prints the file count from the script's own `iter_files()`.
  - It scans a `git archive c7faf0c` export.
  - Files scanned: 28 changed files, 16 code files, and 12 parent directories.
- `artifacts/review-code-tests.txt`
  - Semantic image, F0013 unit, validator and pin suites: 130 passed.
  - Engine image against PostgreSQL with `BRAIN_REQUIRE_POSTGRES=1`, running `test_f0013_gl_release.py`: 23 passed, 0 skipped.

**Pass 2 (head `7ba736c`)**
- `artifacts/review-code-quality-7ba736c.txt`: the same directory-mode scan of a `git archive 7ba736c` export of the 8 re-review paths. It scanned 6 files.
  - No TODO or FIXME.
  - Two lines over 120 characters were added: `ci-gates.yml:162-163`, flagged as CR-R8.
- `artifacts/review-code-tests-7ba736c.txt`
  - Semantic image, `--network none`: 131 passed. That is 130 plus the new CR-R3 test.
  - Coverage run of the new CR-R3 test alone: lines 271 and 278 of `insurance_gl_examples.py` now execute.
  - PostgreSQL, `BRAIN_REQUIRE_POSTGRES=1`, running `test_f0013_gl_release.py`: 23 passed, 0 skipped. This includes the corrected AC6 assertion.
  - Direct SEC-R6 probe: with `BRAIN_DATABASE_URL` containing a password, `_display_url()` renders `postgresql+asyncpg://brain:***@localhost:5432/brain`.

**Pass 3 (head `1de6d09`)**
- `artifacts/review-code-ci-recompile-1de6d09.txt`: I extracted the host recompile step from `ci-gates.yml` at `1de6d09` with `yaml.safe_load`, so the workflow parses. I then ran it as Actions does, with `bash -e`, from `engine/`. `UV_PROJECT_ENVIRONMENT` pointed at a scratch directory, so the checkout was not modified.
  - It ran on Python 3.13.14. Both releases passed `compile --check`, with the same `ontrel:sha256-3602b71f…` and `ontrel:sha256-ca676e33…` refs.
  - Exit status 0.
- Under `bash -e`, a failing command inside a `for` body ends the step (checked: exit 1). So a failing first release cannot be masked by a passing second one.
- After this commit, the only line over 120 characters in `ci-gates.yml` is the pre-existing line 503 (162 characters).

**Checks run in the head images, recorded here only**
- `build_insurance_gl_examples.py --check` returns `stale: []`.
- `validate_semantic_rdf.py --require` returns `findings: []`.
- `compile --check` passes:
  - foundation@1 is `ontrel:sha256-3602b71f…`
  - insurance-gl@1 is `ontrel:sha256-ca676e33…`
- No file under `ontology/` or `planning-mds/examples/` is in the diff, so both releases and the example outputs are byte-identical.
- The fresh G2 run on `7ba736c` confirms the same:
  - `artifacts/g2-semantic-rdf-require.txt`: 0 findings.
  - `artifacts/g2-semantic-module-rdf-examples.txt`: 99 passed.
  - `artifacts/g2-compile-check-*.txt`: pass.
  - `artifacts/test-results/scripts-validation.xml`: 128 tests, 0 failures, 0 skipped. It includes `test_per_query_check_reports_mismatch_and_forbidden_rows`.

**Control experiment** (scratch only, not kept)
- `_mutated_request` with an unmutated re-dump compiles cleanly. So the S0001 AC1 and S0006 AC2 negatives fail because of the mutation, not the harness.

**Pins checked against upstream registries**
- Action SHAs (`git ls-remote --tags`): each equals the floating major tag the workflow used before:
  - checkout = v4
  - upload-artifact = v4
  - setup-python = v5
  - setup-uv = v3
  - setup-node = v4
  - pnpm/action-setup = v4
- SEC-R9 image digests (`docker buildx imagetools inspect`): each matches the registry's current index digest for its tag.
  - `ghcr.io/astral-sh/uv:0.11.31` is `sha256:ecd4de2f…7437`.
  - `python:3.14.4-slim` is `sha256:2ca02f32…b727`.
  - `node:22.23.1-slim` is `sha256:6c74791e…f6b3`.
- `python3 scripts/dev/check_pins.py` at head: all image references are pinned.

**CR-R4 lock regeneration**
- The non-comment body of `artifacts/build-semantic-rdf-lock-readme.txt` (README command output) is identical to the committed `docker/contracts/semantic-rdf-requirements.txt`.
- `git diff c7faf0c 7ba736c` on the lock changes only `# via` comment lines. Pins and hashes are unchanged.

### G2 artifacts, verified against raw files

**Pass-1 evidence for `c7faf0c`, now under `artifacts/head-c7faf0c/`**
- `test-results/engine-full.xml`: 2454 tests, 3 failures, 0 skipped. The 3 failures are the restore cases that need the Docker CLI.
- `../engine-restore-retry` on the host: 3/3 pass.
- 0 failures and 0 skips in each of these:
  - `scripts-validation.xml`: 127
  - `scripts-contracts.xml`: 21
  - `contracts/f0013-semantic.xml`: 98
  - `security/dynamic-gl.xml`: 23
  - `contracts/unit-and-install.xml`: 716
- `artifacts/build-rm02-red-before.txt`: the 8 new RM-02 tests fail on the pre-change code.

**`artifacts/head-737f69e/g2-engine-full-suite.txt`**
- 4 failed, 2450 passed.
- 3 of the failures are the same Docker-CLI restore cases.
- The fourth is the first CR-R2 assertion. It expected `recorded` as `operation_outcome`, but the store writes `succeeded`, with `recorded` and `selected` in `reason_code`.
- Commit `7ba736c` fixes this. My PostgreSQL rerun on `7ba736c` passes it.

**`artifacts/g2-engine-full-suite.txt` and `test-results/engine-full.xml` (full engine suite on `7ba736c`)**
- Finished: 2454 tests, 3 failures, 0 errors, 0 skipped.
- All 3 failures are the known Docker-CLI restore cases:
  - `test_content_restore_v2` [1]
  - `test_content_restore_v2` [2]
  - `test_job_event_reason_migration::test_backup_and_isolated_restore…`
- `test-results/engine-restore-retry.xml` and `g2-engine-restore-retry-host.txt` show those 3 passing on the host.
- The AC6 test that failed on `737f69e` passes.
- `1de6d09` changes no engine code, so this result holds at the final head.

**`artifacts/g2-pg-required-{unset-skips,set-fails,admin-url-unreachable}.txt`** (on `7ba736c`)
- With the env var unset: 1 skip.
- With it set and the URL missing or unreachable: an error, not a skip.

**Other**
- `artifacts/build-engine-lint-types.txt`: ruff passes, the formatter is clean on 299 files, and mypy finds no issues in 150 files.
- `artifacts/g2-installed-probe.txt`: `iso4217_minor_units: 178`, loaded from site-packages.

## Severity-Ranked Findings

| Severity | Pass 1 (`c7faf0c`) | Open at `1de6d09` |
|---|---|---|
| Critical | 0 | 0 |
| High | 0 | 0 |
| Medium | 0 | 0 |
| Low | 7, plus CR-R8 from pass 2 | 1 (CR-R6) |

CR-R1, R2, R3, R4, R5, R7 and R8 are resolved and verified. CR-R6 goes to the operator at G4. No finding blocks.

| ID | Severity | Location | Finding and concrete failure scenario | Status at `1de6d09` |
|---|---|---|---|---|
| CR-R1 | low | `.github/workflows/ci-gates.yml:154-163` | The host recompile step said it proved Python 3.13, but nothing pinned the interpreter. On `ubuntu-latest`, uv could pick any interpreter that satisfies `>=3.13`. | **resolved.** The step now runs `uv run --locked --python 3.13` and prints `python --version`. It uses a separate `UV_PROJECT_ENVIRONMENT: .venv-py313`, so it doesn't replace the `.venv` used by later steps. pytest's default `norecursedirs` (`.*`) skips the extra environment. This matches the local proof in `artifacts/build-host-py313-recompile.txt` (Python 3.13.14). It has not yet been proven on a remote runner. |
| CR-R2 | low | `engine/tests/integration/test_f0013_gl_release.py:369-392` | The AC6 audit assertion `!= "denied"` also accepted `failed` and `attempted`. | **resolved.** It now asserts exact `(event_type, operation_outcome, reason_code)` for each kind: `("ontology_release_review", "succeeded", "recorded")` and `("ontology_release_activate", "succeeded", "selected")`. It also asserts exactly one operation row and an allowed authorization row. The `737f69e` failure shows the assertion is sensitive to the stored fields. The corrected form passes on PostgreSQL (23/23, my rerun). |
| CR-R3 | low | `scripts/validation/insurance_gl_examples.py:271,278`; `scripts/validation/tests/test_f0013_examples.py:66-74` | No test proved that a per-AC RDF node can fail. | **resolved.** The new test takes a declared query that has rows. It feeds that query with `rows: []` and a full-width `*` forbidden pattern. It then asserts both finding types are returned. If `check_rdf_query` always returned `[]`, this test would fail. Coverage confirms lines 271 and 278 execute. |
| CR-R4 | low | `docker/contracts/semantic-rdf-requirements.txt`; `docker/contracts/README.md:40-42` | The lock's provenance comments named temp files that differ from the README's regeneration command. | **resolved.** The comments now name `/tmp/in.txt` and `/tmp/c.txt`, as the README command does. Rerunning the README command gives the committed body byte for byte. Pins and hashes are unchanged. |
| CR-R5 | low | `artifacts/head-c7faf0c/coverage/changed-lines-summary.txt` (`"head": "WORKTREE"`) | The changed-line calculation recorded `WORKTREE` instead of the commit. | **resolved.** `artifacts/coverage/changed-lines.json` now records `"head": "1de6d090e6f459a0c67c395615bf5ff806249da6"` and `"base": "85d19c24…"`. `coverage-report.md` cites the same head. The earlier `WORKTREE` artifact is kept under `artifacts/head-c7faf0c/`. |
| CR-R6 | low | `engine/packages/brain-factslots/src/brain_factslots/answers.py:109-124`; ADR-0084 D3 amendment | The guard now treats any money contract with a `basis` qualifier as a nonnegative, minor-unit-bounded coverage amount. This leaves shipped behaviour unchanged. Scenario: a future module that puts `basis` on a legitimately signed amount would be refused with `decimal_invalid`. | **open, routed to the operator at G4** as part of the ADR-0084 acceptance decision. |
| CR-R7 | low | `scripts/validation/build_insurance_gl_examples.py:84-86`; `scripts/validation/insurance_gl_examples.py:9-13` | E305 spacing, and import order. | **resolved.** Two blank lines now follow `basis_code()`. The imports are grouped as stdlib, third-party (`yaml`, `jsonschema`), then local (`build_insurance_gl_examples`, `rdf_values`). |
| CR-R8 | low | `.github/workflows/ci-gates.yml:162-165` | **New in pass 2.** The two `compile --check` command lines added for CR-R1 were 141 and 143 characters. They exceeded the framework scan's 120-character limit, which `artifacts/review-code-quality-7ba736c.txt` flagged. | **resolved in `1de6d09`.** The step is now a `for release in foundation insurance-gl` loop with a `\` continuation, and every line is 120 characters or fewer. The YAML parses. Run under `bash -e`, the step exits 0 on Python 3.13.14 with both release refs unchanged (`artifacts/review-code-ci-recompile-1de6d09.txt`), and a failure inside the loop still ends the step. |

### Correctness checks on the re-review delta (no finding)

**SEC-R6** (`conftest.py:21-23,42-43`)
- `make_url(...).render_as_string(hide_password=True)` masks the password in both the fail message and the skip message.
- A malformed URL would already raise earlier, in `make_engine(_database_url())`, before the `try`. So this adds no new error path.
- The `harness.py` messages contain no URL.

**SEC-R9** (Dockerfile)
- All three external `FROM` lines use `tag@sha256:<index digest>`, and each matches its registry.
- `check_pins` treats `@sha256:` as pinned.
- The stage aliases are unchanged.
- The fresh G2 image builds on `7ba736c` succeeded: `artifacts/g2-image-{engine,semantic,node,neuron}.txt`.

**Hygiene**
- No TODO, FIXME, debug code or dead code was added.
- The longest added Python line in the re-review delta is 100 characters.

### Pass-1 correctness checks (unchanged at `7ba736c`)

**RM-02(a)** (`compiler.py:512-543`)
- The guard now skips only `foundation`. Before, it ran only for an explicit list of two module IDs.
- The shipped releases hold only foundation, insurance-core and general-liability. So the guard runs for the same modules as before, and both `compile --check` runs pass.
- The schema requires `labels.en-US` and `definition`, so these lookups cannot raise `KeyError`.

**RM-02(b)**
- The guard code itself is unchanged; only the namespace and local-name condition was removed.
- The existing test `test_no_declared_basis_keeps_static_money_compatibility` checks the opposite case: a money contract with no `basis` qualifier still accepts `-1.2345`.

**RM-06**
- Both skip sites are guarded, and the local default (skip) is kept.

**RM-07**
- The lock file is inside the build context.
- `--require-hashes` covers all 8 packages.

**RM-08**
- The probe imports after the site-packages location check.

**RM-05**
- Splitting the three long strings over several lines leaves their text identical.
- The two `KeyError`s are now named `ValueError`s, and both are tested.
- The import cycle is removed.
- `normalized.json` is now read once.

### FR-CR-01 closure: the PR #85 post-closeout delta

I reviewed this delta independently. **It is correct and changes no behaviour, so FR-CR-01 is closed by this report.**

**`authoring.py:398-406`**
- Only a rename, from `name` to `qualifier_name`.
- The `for` loops at lines 333 and 371 rebind `name` before it is used. No later read depended on the old shadowed value.
- The logic and the message text are unchanged.

**`ontology_releases.py:414-428`**
- Keyword arguments now map the seven selected columns to `PredicateRow`'s first seven fields, in the same order. The values are identical.
- `qualifier_code_values` is still passed by keyword.

**`ci-gates.yml` `fetch-depth: 0`**
- Evidence reconciliation needs it to resolve each run's recorded baseline. The only side effect is a deeper clone.
- At head the checkout also has `persist-credentials: false`. No later step in the job uses git credentials.

**`check_pins.py`**
- A `FROM <alias>` is exempt only if the same Dockerfile declared that alias earlier.
- Alias matching is case-insensitive, as Docker's is.
- An external base declared with an alias is still checked, so `FROM python:latest AS build` is reported.
- The tests cover:
  - reusing a stage;
  - an alias that does not hide an unpinned base;
  - the alias set being local to each Dockerfile.
- The real Dockerfile passes. At head its external bases are also digest-pinned.

## Non-Blocking Recommendations With Owner/Follow-up

- [low] CR-R6: confirm at G4 ADR-0084 acceptance that any basis-qualified money predicate is a nonnegative coverage amount, so later line-of-business modules use another qualifier for signed amounts — owner: Architect / operator; follow-up: G4 ADR-0084 acceptance decision of this run

The other findings are resolved at `1de6d09`; the Severity-Ranked Findings table records how each was verified. CR-R1, R2, R3, R4 and R7 were fixed in `737f69e` and `7ba736c`, CR-R8 in `1de6d09`, and CR-R5 in the evidence.

## Vertical-Slice Completeness

This is a remediation delta, not new scope. Across the whole range it adds no story, route, migration, grant or ontology byte. `ontology/`, `planning-mds/examples/` and migrations are all absent from `85d19c2..1de6d09`.

Every code-touching remediation item ships its source, tests, CI wiring and evidence:

| Item | Source and wiring | Proof |
|---|---|---|
| RM-02 | engine guards; ADR amendment; KG binding | red-before and green tests |
| RM-04 | — | engine, semantic and PostgreSQL tests |
| RM-05 | validators | tests; byte-identical `--check` |
| RM-06 | workflow; fixture guard; Python 3.13 pin | control and failure proofs |
| RM-07 | Dockerfile; hash lock; README | regeneration proof |
| RM-08 | probe | installed run |
| SEC-R6 | conftest masking | probe |
| SEC-R9 | digest pins | registry match; image builds |

No UI or API surface changed.

Open seam. This is a lifecycle step, not a code defect:
- **Remote CI has not run.** Branch `fix/F0013-review-remediation` is not on origin, so `gh run list` returns nothing. The remote proof of the RM-06 changes and the CR-R1 interpreter pin is still pending. The CR-R1 and CR-R8 step is proven locally under `bash -e` (`artifacts/review-code-ci-recompile-1de6d09.txt`).

The full engine suite on `7ba736c` has finished; see Validation Artifacts.

## AC / Test Adequacy

The new and strengthened tests prove what they claim.

**S0004 AC3: deny before resolve**
- The spy on `FactAnswerPolicy.canonical_value` covers the only answer-boundary entry for a commit.
- `resolutions == [slot]` after the 422 proves the spy is live, so the check is not vacuous.
- The list is still unchanged after the 404 for an unauthorized principal. That proves the denial happens before the slot is loaded.
- The no-write counts are kept.

**S0004 AC5: audit linkage**
- The test joins three tables: `canonical_fact_version → canonical_commit.authorization_decision_id → audit_event.decision_id`.
- The join returns exactly the three basis values, each with an allowed decision under one action.
- Duplicate rows would break the sorted equality, so the check cannot pass by accident.

**S0006 AC6**
- At `7ba736c` the test asserts the exact stored event type, outcome and reason for both the review and the activation (CR-R2 resolved).
- The `737f69e` failing run shows the assertion is falsifiable.

**S0001 AC1 and S0006 AC2**
- Variants on the real modules: range, missing digest, `latest`, and a one-byte foundation change.
- The control experiment isolates each mutation.

**S0001 AC3 generalisation**
- A synthetic `prop` module that copies a foundation label or definition is refused. The message names both terms.
- This test was red before RM-02.

**RM-02(b)**
- The basis guard applies to `test`, `fnd` and `prop` namespaces, and the red-before run confirms it.
- The no-basis compatibility test keeps the opposite case covered.

**Per-AC RDF nodes**
- An inventory test enforces one node per declared query.
- There are 8 per-query nodes, an integrity node, and an aggregate cross-check.
- The new falsifiability test proves a node can fail (CR-R3 resolved).

**RM-05**
- Named-error tests cover an unknown basis label and a missing location endorsement.

Every test maps to an AC or RM purpose, and every AC in the remediation scope has a test.

## Architecture Compliance

**Engine guards**
- No engine code names an F0013 module or a GL predicate any more (FR-ARCH-01 / FR-CR-04 closed). This fits ADR-0011 composable modules.
- The change is recorded as an ADR-0084 amendment. Accepting it is the operator's decision at G4 (CR-R6).

**Layering**
- Layering is unchanged.
- The engine package graph gains no dependencies.
- The RDF tools stay confined to the `semantic-validation` image stage, which is hash-locked.

**Supply chain**
- At top level, CI permissions are `contents: read`.
- All actions are pinned to the same code as their former tags.
- Checkouts use `persist-credentials: false`.
- Since `737f69e`, every external container base is pinned by index digest (SEC-R9). These changes only reduce privilege or tighten pinning.

**Validator refactor**
- It removes an import cycle.
- `rdf_values.py` is bound in the KG.
- RM-09 adds bindings for the previously unbound surfaces.

**RM-12**
- The framework `check-code-quality.py` fix is correctly out of product scope.
- This review used the unmodified script with directory arguments and a printed file count, as FR-CR-03 asks.

## Coverage Verification

**Current raw artifact:** `artifacts/coverage/changed-lines.json`, base `85d19c24…`, head `1de6d090e6f459a0c67c395615bf5ff806249da6`. Its totals match `coverage-report.md`:

| Scope | Covered / changed lines | Percent |
|---|---|---|
| Authored | 51 / 51 | 100.0% |
| Generated | 0 / 0 | — |
| All | 51 / 51 | 100.0% |

The floor is 80%. No changed path is unmeasured, and the status is `pass`.

Per file:

| File | Covered / changed |
|---|---|
| `answers.py` | 5/5 |
| `compiler.py` | 1/1 |
| `build_insurance_gl_examples.py` | 6/6 |
| `insurance_gl_examples.py` | 32/32 |
| `rdf_values.py` | 6/6 |
| `validate_semantic_rdf.py` | 1/1 |
| `fact_values.py` | 0 executable (docstring) |

Two changes since pass 1:
- `insurance_gl_examples.py` went from 31 to 32 changed lines because of the CR-R7 import reorder.
- Lines 271 and 278, previously missed, are now executed by the CR-R3 test. I confirmed this independently in `artifacts/review-code-tests-7ba736c.txt`.

The pass-1 figure of 48/50 (96.0%, labelled `WORKTREE`) is kept under `artifacts/head-c7faf0c/coverage/` for history.

`scripts/contracts/installed_probe.py` stays listed as out-of-process, with execution evidence in `artifacts/g2-installed-probe.txt`. It is not counted as covered.

`1de6d09` adds no executable source line.

## Result

**Verdict:** PASS WITH RECOMMENDATIONS

Result: PASS WITH RECOMMENDATIONS

- Reviewer: Claude / independent Code Reviewer
- Date: 2026-12-14
- Reviewed head: `1de6d090e6f459a0c67c395615bf5ff806249da6`. Base: `85d19c2`. Code was re-reviewed at `7ba736c`, plus the CI-only delta in `1de6d09`.
- Findings: 0 critical, 0 high, 0 medium. Low: CR-R1, R2, R3, R4, R5, R7 and R8 are resolved and verified. CR-R6 is open and non-blocking, routed to the operator at G4 with an owner and a follow-up.
- **Remediation delta:** `85d19c2..1de6d09` is correct.
  - RM-02 leaves `foundation@1` and `insurance-gl@1` unchanged; both pass `compile --check` byte-identical. It is also correct for future modules.
  - The tests are non-vacuous, shown by the red-before run, the control experiment and the falsifiability test.
  - The validator refactor produces byte-identical output.
  - SEC-R6 and SEC-R9 are correctly implemented.
  - The CR-R8 loop keeps fail-fast semantics.
- **Tests and coverage:**
  - Full engine suite: 2454 tests. All pass except the 3 runtime-blocked restore cases, which pass on the host retry.
  - Changed-line coverage: 51/51 = 100%.
- **FR-CR-01:** the PR #85 delta is independently reviewed and correct, and it is unchanged at head. This report is its review of record.
- **FR-CR-03:** quality scans were run on directories with non-zero file counts, recorded in `artifacts/review-code-quality.txt` and `artifacts/review-code-quality-7ba736c.txt`.
- **Scope of this verdict:** it covers head `1de6d09` only, which is the manifest `scm.head_ref`. Any later source change requires this review to be repeated.
- **Later ordered steps:** remote branch CI, the security and deployability reviews, operator G4 and later gates remain their own steps.
