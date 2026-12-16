# Security Review Report — F0013-insurance-core-gl-ontology run 2026-12-13-bc44f6c0

**Verdict: PASS WITH RECOMMENDATIONS.**

## Summary

This is an independent G3 security review of the full F0013 security surface. It was first done at head `c7faf0c` and re-reviewed at `7ba736c`. The **final reviewed head is `1de6d090e6f459a0c67c395615bf5ff806249da6`**, base `85d19c2`. Since `7ba736c`, `1de6d09` changes only a CI loop refactor and a generated KG coverage report. The review closes FR-SEC-01..05 and FR-PM-06 from feature review `2026-12-13-89b8cdfd`.

**Open findings at final head `1de6d09`: critical 0, high 0, medium 1, low 2.**

**Resolved:**
- **R1–R5:** the SEC-01 advisories, at their raw severities of 1 critical, 3 high and 1 low.
- **R6:** the password in the test database URL is now masked.
- **R9, Dockerfile half:** base images are now digest-pinned.
- **R10:** the manifest dependency entry now cites the frontend audit.
- **R11:** evidence pointers now name the final head and the `1de6d09` scan set.

**Open:**
- **R8 (medium):** outside F0013 scope and predates it; escalated to the operator.
- **R7 (low):** KG extractor traceability, a follow-up outside F0013.
- **R9, CI host half (low):** the CI host extra is still installed without hashes.

No authorization, validation, persistence, audit or configuration defect was found on the F0013 surface. All four scan classes ran and none is waived.

Every scan class was re-run on `1de6d09`. The scanned snapshot is byte-identical to `git show 1de6d09` on 125/125 files, and the images were built by `git archive 1de6d09`. My independent `7ba736c` dynamic rerun (23/23) is kept as corroboration; the runtime code is the same.

| Raw tool metadata, final head 1de6d09 | Critical | High | Medium | Low | Reviewer disposition |
|---|---:|---:|---:|---:|---|
| pnpm audit, lockfile sha256 `e23ec62b…a742c4` (442 deps) | 0 | 0 | 0 | 0 | Clean; SEC-01 resolved |
| pip-audit, semantic image venv (97 entries, 15 editable skipped) | 0 | 0 | 0 | 0 | Clean |
| Semgrep p/python, 125-path scope (18 .py analysed) | 0 | 0 | 0 | 0 | Clean |
| Gitleaks, 125-path scope | 0 | 0 | 0 | 0 | Clean |
| Bandit, 19 changed sources incl. generated contracts | 0 | 0 | 0 | 8 | B101 type-narrowing asserts, informational |
| Targeted DAST on final engine image (plus reviewer rerun at 7ba736c) | 23 passed | | | | 0 failures, 0 errors, 0 skips |
| Semgrep whole-repo (supplementary, c7faf0c) | 40 results | | | | 0 in F0013 scope; triaged out-of-scope |
| Gitleaks whole-repo (supplementary, c7faf0c) | 328 results | | | | 0 in F0013 scope; 8 hits are real-looking values (F0013-SEC-R8), the rest are digests or URLs |

## Scope

- Feature: F0013 — Insurance Core GL ontology; run `2026-12-13-bc44f6c0` (drift-reconcile, rerun of `2026-12-11-b713d54f`).
- Reviewer: Claude / independent Security Reviewer. I did not write any of the code under review.
- **Reviewed head: `1de6d090e6f459a0c67c395615bf5ff806249da6` (final).** Earlier passes were at `c7faf0c` and `7ba736c`. Base `85d19c2` for the remediation delta. The F0013 delivery baseline `9cf9de4f817e4d1bdc415dae4f341492314fcfc0` was used for the full-feature surface.
- **Security-relevant delta `c7faf0c..7ba736c`:**
  - `engine/tests/integration/conftest.py` (R6 masking);
  - `docker/contracts/Dockerfile` (digest-pinned bases);
  - `docker/contracts/semantic-rdf-requirements.txt` (comment-only regeneration);
  - `.github/workflows/ci-gates.yml` (recompile step uses `UV_PROJECT_ENVIRONMENT=.venv-py313` and `uv run --locked --python 3.13`);
  - `engine/tests/integration/test_f0013_gl_release.py` (exact audit-field assertions);
  - formatting/import order plus one new falsifiability test in `scripts/validation/*`;
  - KG projections.

  No engine source or app route changed. Then `7ba736c..1de6d09` wraps the CI recompile step in a loop over the fixed literal list `foundation insurance-gl`, with no permission, pin or credential change, and regenerates `planning-mds/knowledge-graph/coverage-report.yaml`.
- `security_sensitive_scope: true` in the manifest. This closes FR-SEC-02.
- **Scan scope:** `artifacts/security/scan-scope.txt`, 125 paths, the same path set as at `c7faf0c`.
  - The scanned snapshot is byte-identical to `git show 1de6d09` on 125/125 files.
  - FR-SEC-01's previously unscanned files are all in scope.
  - Evidence: `artifacts/security/review-head-1de6d09-verification.txt`; earlier passes in `artifacts/security/review-head-7ba736c-verification.txt` and `artifacts/security/review-scan-triage.txt`.
- **Environment:** local Docker images built by `git archive <head> | docker build` and a disposable local PostgreSQL. My probes were read-only: `docker run --network none`, `gh api`, `docker buildx imagetools inspect` and PyPI metadata. The only database writes were the dynamic suite's own disposable test databases.

## Reviewed Surfaces

- **Runtime engine (PR #85 + remediation; unchanged `c7faf0c..1de6d09`):**
  - `brain_factslots/answers.py`: the RM-02 basis-qualified money guard.
  - `brain_ontology/compiler.py`: the RM-02 foundation-reuse guard.
  - `brain_persistence/ontology_releases.py`: keyword `PredicateRow`; per-release code values.
  - `brain_ontology/authoring.py`: qualifier validation.
  - `brain_factslots/resolution.py`, `predicates.py`, `brain_domain/fact_values.py` and `brain_persistence/fact_slots.py`.
  - Generated contracts.
- **Authorization entry points, unchanged since `9cf9de4`:** `engine/apps/**`, `brain_ontology/service.py` and migrations.
- **Test harness:** `engine/tests/fixtures/assertions/harness.py`, `engine/tests/integration/conftest.py` and `test_f0013_gl_release.py`.
- **CI:** `.github/workflows/ci-gates.yml` and `kg-reproducibility.yml`.
- **Containers:** `docker/contracts/Dockerfile`, `semantic-rdf-requirements.txt` and `scripts/dev/check_pins.py`.
- **Offline tooling:** `scripts/validation/*` and `scripts/contracts/installed_probe.py`.
- **Frontend:** `experience/pnpm-lock.yaml` and generated contract JSON.
- **Ontology modules and the `insurance-gl@1` release.**
- **Prior evidence:**
  - the prior run's report and threat model `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/artifacts/security/feature-threat-model.md`;
  - the maintenance package `planning-mds/operations/evidence/maintenance/2026-12-12-frontend-dev-dependencies/`;
  - the feature review report.

## Threat Boundary

The STRIDE model from the prior run still applies. F0013 adds no principal, role, grant, HTTP route, migration, deployed service or application secret. This run changes the following trust-relevant points:

| Subject | Resource | Change at head and control |
|---|---|---|
| Authorized ServicePrincipal | GL money facts (`fact_slot:commit`) | RM-02 applies the nonnegative/minor-unit check to every money contract that declares a `basis` qualifier. This is stricter. In shipped releases exactly `gl:limit`, `gl:deductible` and `gl:retention` match. |
| Offline module author | Composed ontology modules | Foundation-copy refusal applies to every non-foundation module (`compiler.py:517`). Stricter. |
| Third-party package/image supplier | Validation images | RDF transitive set hash-locked with `--require-hashes`. All base images pinned by tag plus index digest at `7ba736c`. |
| CI workflow / GITHUB_TOKEN | Repository contents | `permissions: contents: read`; SHA-pinned actions; `persist-credentials: false` on all 8 checkouts. |
| Test harness operator | CI PostgreSQL proof steps | `BRAIN_REQUIRE_POSTGRES=1` turns a skip into a failure: test-only and fail-closed. Messages now mask the password. |

## Auth / Authz

- **Ontology install/review/activate/rollback:** `engine/packages/brain-ontology/src/brain_ontology/service.py:100` wraps every command in `AuthorizationExecution.mutate`. It checks the tenant/KB scope before work and audits denials, scope mismatches, refusals and conflicts. The file is unchanged since `9cf9de4`.
- **Fact commit:** `engine/apps/api/src/brain_api/routes/facts.py:292` runs `FactAnswerPolicy`, including the RM-02 guard and the stored-basis comparison, inside the `mutate` operation, after all additional read keys are authorized. A denied principal receives a non-disclosing 404.
- **Slot resolution:** `brain_factslots/service.py:93` runs inside `mutate`. `resolution.py:169` refuses unknown qualifier codes before slot creation.
- **RM-02 guard change:** it runs only after authorization and only adds refusals.
- **Persistence read:** `ontology_releases.py:379-429` filters on `tenant_id`, `knowledge_base_id` and `release_ref` with bound parameters. Code values are grouped per `release_ref`.
- **`BRAIN_REQUIRE_POSTGRES`:** at `1de6d09` it is read only in `engine/tests/fixtures/assertions/harness.py` and `engine/tests/integration/conftest.py`. It is set only in `ci-gates.yml` (two `runtime-stack` steps). No package source, app, Dockerfile or compose file reads or sets it, so it cannot weaken production. G2 skip/fail/unreachable proofs exist for both heads.
- **Audit assertions:** at `1de6d09` (unchanged since `7ba736c`), `test_gl_review_activation_concurrency_and_rollback_preserve_slot_pin` asserts the stored review and activation audit fields exactly: `event_type`, outcome `succeeded` and reason `recorded`/`selected`, plus an allowed authorization decision. It passed in my rerun.
- **KG caller check:** the graph omits `FactSlotService.resolve` and `document_dates.py` gate callers. The source confirms the gate is called. This is F0013-SEC-R7, now a recorded follow-up outside F0013.

## Validation

- **YAML:** loaded only through `yaml.safe_load` (`authoring.py:160`, `scripts/validation/*`). Authoring refuses absolute and `..` targets (`authoring.py:240`).
- **XML / RDF:** no XML parser on F0013 paths. RDF parsing is offline over repo-local files. The JSON-LD files have no `@context`, so there is no remote fetch.
- **SQL:** SQLAlchemy Core with bound parameters. The `PredicateRow` keyword change is a constructor refactor with unchanged scope filters. The test-only `w.rows(...)` audit query in `test_f0013_gl_release.py` uses `%s` bound parameters.
- **Money:**
  - `answers.py:109-131` refuses a negative amount or excess scale without rounding, then refuses a basis mismatch before any version write.
  - The ISO 4217 snapshot is an offline `MappingProxyType` covering all 177 allowlisted codes.
  - The installed-wheel probe loads the snapshot from site-packages.
- **`check_pins.py`:** stage aliases are exempt only after their own `FROM … AS` line. At `7ba736c` it passes with tag-plus-digest references.
- **Validation scripts:** the `scripts/validation/*` changes at `7ba736c` are import order and blank lines, plus a falsifiability test for the per-query RDF check. There is no change to input handling.

## Audit / Logging

- Existing atomic audit is unchanged.
- **Dynamic proof at `1de6d09`:** the final engine image passed 23 tests with 0 failures, 0 errors and 0 skips, run with `BRAIN_REQUIRE_POSTGRES=1` (`artifacts/security/dynamic-gl.xml`). It is corroborated by my independent 23/23 rerun at `7ba736c` (`artifacts/security/review-dast-7ba736c.txt`), whose runtime code is identical. It covers:
  - denied/failed installs leave no rows and record audit;
  - exact review and activation audit fields;
  - commit-to-audit linkage;
  - refusals write no version.
- No new log sink or PII field is added.
- **R6 resolved:** `engine/tests/integration/conftest.py` now emits `_display_url()`, which is `make_url(...).render_as_string(hide_password=True)`, in both the fail and skip messages. Probe in the head image: a synthetic URL renders as `postgresql+asyncpg://user:***@db:5432/x`.

## Secrets / Config

**CI (FR-SEC-04, closed).** Verified in `artifacts/security/review-ci-config-verification.txt`:

- top-level `permissions: contents: read` in both workflows;
- no `pull_request_target`;
- no `secrets.*` and no push;
- `persist-credentials: false` on 8/8 checkouts;
- all six action SHAs resolve to their commented tags via `gh api`.

The recompile step adds `UV_PROJECT_ENVIRONMENT=.venv-py313` and `uv run --locked --python 3.13`. `--locked` refuses lockfile drift. At `1de6d09` the step loops over a fixed literal list, with no interpolated untrusted input and no new token. At `1de6d09`: permissions are unchanged, 8/8 checkouts have `persist-credentials: false`, and there are 0 unpinned `uses:`. CI Authentik secrets are generated per run.

**Docker supply chain (FR-SEC-03 closed; R9 Dockerfile half resolved).**

- `semantic-rdf-requirements.txt` at `7ba736c` differs from `c7faf0c` only in `# via` comment lines. Pins and all 41 hashes are identical, and those hashes were verified against PyPI (`artifacts/security/review-hashlock-verification.txt`).
- All external `FROM` lines are now `tag@sha256:<index digest>`. I resolved each tag in the registry and it equals the pinned digest:

  | Image | Index digest |
  |---|---|
  | `ghcr.io/astral-sh/uv:0.11.31` | `ecd4de2f…7437` |
  | `python:3.14.4-slim` | `2ca02f32…b727` |
  | `node:22.23.1-slim` | `6c74791e…f6b3` |

  Evidence: `artifacts/security/review-head-7ba736c-verification.txt` §E.
- Images run as non-root.

**R9 host half (open, outside F0013).** The CI `product-gates` job still installs the root `semantic-rdf` extra without hashes (`ci-gates.yml`, `pip install -e '.[test,semantic-rdf]'`).

**Secret scanning.** No application secret or config key is introduced, and the strict planning-artifact audit passes. R8, the committed F0001 local Authentik values in two evidence reports, is escalated to the operator. Supporting fact: the running local `brain-authentik-server` and `-worker` containers use values that differ from the committed ones. I compared them without printing either.

## Scan Disposition

| Class | Ran | Result / Finding summary | Artifact or waiver reason |
|---|---|---|---|
| dependency | Yes | pip-audit over the semantic image venv built from `1de6d09`: 97 entries, 0 vulnerabilities, 15 editable skipped. pnpm audit of the lockfile (unchanged since `85d19c2`, sha256 `e23ec62b…a742c4`): 442 deps, 0 advisories. | `artifacts/security/dependency-python.json`, `artifacts/security/dependency-frontend.json`, `artifacts/security/review-sec01-reclassification.txt` |
| secrets | Yes | Gitleaks v8.24.3, 125-path snapshot of `1de6d09`: 0 findings. Supplementary whole-repo scan at `c7faf0c`: 328 hits, 0 in scope (8 hits are the real-looking R8 values). | `artifacts/security/secrets-gitleaks-20261214-090605.sarif`, `artifacts/security/secrets-gitleaks-20261214-045552.fullrepo.sarif`, `artifacts/security/review-scan-triage.txt` |
| sast | Yes | Semgrep 1.100.0 p/python (151 rules) on `1de6d09`: 18 Python files analysed, 0 findings. Bandit 1.8.6: 8 low B101 asserts, informational. Supplementary whole-repo Semgrep at `c7faf0c`: 40 results, 0 in scope. | `artifacts/security/sast-semgrep-20261214-090606.sarif`, `artifacts/security/sast-bandit.json`, `artifacts/security/sast-semgrep-20261214-045600.fullrepo.sarif` |
| dast | Yes | Targeted dynamic assessment of the real ASGI app plus migrated PostgreSQL on the final `1de6d09` engine image: 23 passed, 0 failed, 0 errors, 0 skipped. Corroborated by my independent rerun at `7ba736c` (23/23), whose runtime code is identical. No new route or listener exists. | `artifacts/security/dynamic-gl.xml`, `artifacts/security/dynamic-dast-disposition.json`, `artifacts/security/review-dast-7ba736c.txt` |

No scan class is waived. Earlier scan sets are archived under `artifacts/head-c7faf0c/security/` and `artifacts/head-737f69e/security/`. The manifest `security_scans` entries and the DAST disposition now point at the `1de6d09` artifacts, and every pointer resolves (`artifacts/security/review-head-1de6d09-verification.txt` §F).

## OWASP Top 10 Coverage

| Category | Status | Notes |
|---|---|---|
| A01 Broken Access Control | OK | `mutate` gates on install/review/activate/rollback, commit and slot resolution; scoped reads; non-disclosing 404 proven dynamically at `1de6d09`. |
| A02 Cryptographic Failures | N/A / OK | No crypto change. Digests and lock hashes reproduce. |
| A03 Injection | OK | Bound queries, `safe_load`, no XML, no shell; Semgrep clean. |
| A04 Insecure Design | OK | Stored basis is authoritative. RM-02 guards are fail-closed. |
| A05 Security Misconfiguration | OK | Least-privilege CI token, no persisted credentials, non-root images. The test-only env switch is fail-closed with masked messages. |
| A06 Vulnerable / Outdated Components | OK (resolved) | SEC-01 (1 critical, 3 high, 1 low raw) resolved; audits clean. RDF set hash-locked; base images digest-pinned. Residual: CI host extra unhashed (R9). |
| A07 Identification & Authentication | N/A | No identity, token or session change. |
| A08 Software & Data Integrity | OK | SHA-pinned actions, `--require-hashes`, digest-pinned bases, `uv run --locked`, locked release digests. |
| A09 Security Logging & Monitoring | OK | Audit fields asserted exactly (since `7ba736c`; passes at `1de6d09`). |
| A10 SSRF | N/A | No runtime network fetch. JSON-LD has no remote context. |

## Story Security Decisions

| Story | Decision | Proof at final head 1de6d09 |
|---|---|---|
| F0013-S0001 | PASS | The foundation-reuse guard covers any composed module (`compiler.py:517`; `test_foundation_reuse_guard_covers_any_composed_module`). Inexact foundation dependency and byte change are refused. |
| F0013-S0002 | PASS | Declarative/example contracts only; safe loaders; no grant introduced. |
| F0013-S0003 | PASS | Codes, not wording; qualifier `code_of`/`range` must resolve. |
| F0013-S0004 | PASS | Dynamic suite at `1de6d09`: 10 refusal cases write no version; denied principal gets 404; unknown codes refused before slot creation. RM-02 guard covered by `test_any_basis_qualified_money_is_guarded_whatever_its_namespace`. |
| F0013-S0005 | PASS | No authority or data-boundary change. |
| F0013-S0006 | PASS | Atomic/idempotent install, denied/failed install leaves no rows, review/activation audit fields asserted exactly, concurrency and rollback all pass at `1de6d09`. |
| F0013-S0007 | PASS | Hash-locked semantic image, digest-pinned bases and SHA-pinned CI verified independently. |

## Findings

Open at final head `1de6d09`: critical 0, high 0, medium 1, low 2. Resolved in this run: critical 1, high 3, low 4 (R1–R5, R6, R10 and R11), plus the Dockerfile half of R9. FR-SEC-01..05 and FR-PM-06 are closed.

### SEC-01 reclassification (FR-PM-06)

The prior G3 report grouped five raw advisories as one "medium" item, F0013-SEC-01. Its G4 gate then computed critical 0 / high 0 without a `mitigation:` clause. That severity was dishonest at the gate. The dev-only exploitability argument does not change raw severity. The advisories are reclassified below at raw severity, and all are **resolved**. The fix landed in `85d19c2`, and the lockfile is unchanged through `1de6d09`. Evidence: `artifacts/security/review-sec01-reclassification.txt`.

#### F0013-SEC-R1 — cross-spawn GHSA-ghv9-86vm-4v8m

Severity: critical (raw). Location: `experience/pnpm-lock.yaml:1467,3468`. Status: **Resolved.** 7.0.6 → 7.1.2 (patched ≥7.1.0). Development-only path, `eslint>cross-spawn`. Exploit scenario: Windows batch-file command injection when attacker-controlled arguments are spawned.

#### F0013-SEC-R2 — cross-spawn GHSA-m6qr-m48x-3xhh

Severity: high (raw). Location: `experience/pnpm-lock.yaml:1467`. Status: **Resolved.** 7.1.2 meets the patched range ≥7.1.0. Windows argument injection.

#### F0013-SEC-R3 — cross-spawn GHSA-w3gc-668g-rf8f

Severity: high (raw). Location: `experience/pnpm-lock.yaml:1467`. Status: **Resolved.** 7.1.2 meets the patched range ≥7.1.1. Windows command injection for non-plain commands.

#### F0013-SEC-R4 — ws GHSA-37g9-w4hg-h9qr

Severity: high (raw). Location: `experience/pnpm-lock.yaml:2424,4313`. Status: **Resolved.** 8.21.3 → 8.23.2 (patched ≥8.23.0). Development-only path `vitest>jsdom>ws`. Pong-response memory-exhaustion DoS.

#### F0013-SEC-R5 — minimatch GHSA-3924-r96c-gp9w

Severity: low (raw). Location: `experience/pnpm-lock.yaml:1969,3947`. Status: **Resolved.** 11.0.9 → 11.0.12 (patched ≥11.0.10).

Resolution evidence for R1..R5:

- Maintenance `audit-before.json` raw metadata: critical 1, high 3, low 1.
- `audit-after.json` and `audit-installed.json`: 0 advisories.
- This run's head audit (`artifacts/security/dependency-frontend.json`): 0 advisories across 442 dependencies.
- The lockfile sha256 `e23ec62b…a742c4` is identical at `85d19c2`, `c7faf0c`, `7ba736c` and `1de6d09`, and in the audit image.

No critical or high item remains open, so no PM `mitigation:` line is needed. The G4 record should state these raw severities as resolved, not as a "medium" grouping.

### SEC-05 addendum (FR-SEC-05)

Security Reviewer addendum to F0013-SEC-01 of run `2026-12-11-b713d54f`, recorded here because the prior run is read-only.

- The prior report and its `dependency-summary.json` stated that F0013 "changes no dependency/lockfile". That is incorrect. `85d19c2` (PR #85 squash) changes `experience/pnpm-lock.yaml` by 12 lines: the maintenance fix for cross-spawn, ws and minimatch.
- The lockfile is part of the F0013 delivered surface and is in this run's scan scope: gitleaks clean, pnpm audit clean.
- I independently re-verified the resolution recorded in `planning-mds/operations/evidence/maintenance/2026-12-12-frontend-dev-dependencies/resolution.json`. F0013-SEC-01 is **resolved** (2026-12-12, before its 2026-12-19 target), with no residual risk.

### Closure of FR-SEC-01..04

- **FR-SEC-01: closed.** The final scans ran over a snapshot byte-identical to the final committed head `1de6d09` (125/125). The PR #85 delta was reviewed manually.
- **FR-SEC-02: closed.** `security_sensitive_scope: true`.
- **FR-SEC-03: closed.** Hash lock verified; pins and hashes unchanged through `1de6d09`.
- **FR-SEC-04: closed.** Permissions, SHA pins and `persist-credentials` verified.

### F0013-SEC-R6 — Test helper echoed the database URL with its password

Severity: low. Location: `engine/tests/integration/conftest.py`, `_display_url()` and the `pytest.fail`/`pytest.skip` messages. Status: **Resolved at `737f69e`, present at `1de6d09`.** Both messages now use `make_url(...).render_as_string(hide_password=True)`. Probe output masks the password as `***`.

### F0013-SEC-R7 — KG caller set for the authorization gate is incomplete

Severity: low. Location: `brain_factslots/service.py:93`, `brain_persistence/document_dates.py:332,484`. Status: **open; recorded as a follow-up outside F0013.** The caller list comes from the pinned framework symbol extractor, and the gap predates F0013.

- **Runtime impact:** none. The source calls the gate, and the dynamic tests pass.
- **Why it matters:** a graph-only review could miss the slot-resolution mutation path.
- **Remediation:** extend the extractor or bindings to capture these callers.

### F0013-SEC-R8 — Real-looking local Authentik credentials retained in committed evidence

Severity: medium. Location: `planning-mds/operations/evidence/runs/2026-09-08-b5af1e54/artifacts/security/gitleaks-report.json` (lines 9-10 and 29-30) and `planning-mds/operations/evidence/runs/2026-09-12-855d2b93/artifacts/security/gitleaks-report.json` (lines 9-10 and 29-30). Status: **open; escalated to the operator. Outside F0013 scope and predates it** (committed in F0001 `5b8a5f7`).

- **What:** the F0001 supplementary gitleaks reports were kept unredacted. They contain a developer's local `.env` `AUTHENTIK_SECRET_KEY` and `AUTHENTIK_BOOTSTRAP_PASSWORD`. The repository is public.
- **Mitigating facts:**
  - no local `.env` exists now, and `.env` is gitignored;
  - CI generates fresh values per run;
  - the currently running local Authentik containers use **different** values.
- **Exploit scenario:** any other environment that still uses these values could have its signing key or bootstrap admin password reused by anyone reading the repository.
- **Not F0013-blocking:** F0013 neither introduced nor touched these files.
- **Remediation (operator decision):**
  - rotate wherever the values were used;
  - redact the two reports, keeping rule/file/line metadata;
  - treat the values as permanently burned or rewrite history;
  - make retained scan reports redacted by default.

### F0013-SEC-R9 — Supply-chain residuals outside the hash lock

Severity: low. Status: **partially resolved.**

- **Dockerfile half: resolved.** From `737f69e` (unchanged at `1de6d09`) all external bases are `tag@sha256` with registry-verified index digests, and `check_pins.py` passes.
- **CI host half: open; recorded as a follow-up outside F0013.** `.github/workflows/ci-gates.yml` `product-gates` runs `python -m pip install -e '.[test,semantic-rdf]'` without hashes. This predates F0013.
- **Why it matters:** a compromised transitive release could enter CI planning-tool runs. This is not a deployed runtime.
- **Remediation:** install the CI extra from a hash lock.

### F0013-SEC-R10 — Manifest dependency scan entry cited one of two artifacts

Severity: low. Location: `evidence-manifest.json` `security_scans.dependency`. Status: **Resolved.** `additional_artifacts` now lists `artifacts/security/dependency-frontend.json`, and the file exists.

### F0013-SEC-R11 — Evidence pointers not moved forward to the final head

Severity: low. Location: `evidence-manifest.json` and `artifacts/security/dynamic-dast-disposition.json`. Status: **Resolved at final head `1de6d09`.**

- **What it was:** at `7ba736c`, `scm.head_ref` and the secrets/sast/DAST pointers named moved or stale artifacts, and the scan set had run on `737f69e`.
- **Now:**
  - `scm.head_ref` is `1de6d090e6f459a0c67c395615bf5ff806249da6`;
  - `security_scans` names `secrets-gitleaks-20261214-090605.sarif`, `sast-semgrep-20261214-090606.sarif` and both dependency JSONs;
  - the DAST disposition describes the final head and points to `artifacts/security/dynamic-gl.xml` (23/0/0/0);
  - all scans re-ran on a snapshot byte-identical to `1de6d09`;
  - every pointer resolves.
- **Evidence:** `artifacts/security/review-head-1de6d09-verification.txt`.

### Open recommendations

- [medium] Rotate any environment that used the F0001 local Authentik secret key/bootstrap password and redact the two retained F0001 gitleaks reports (F0013-SEC-R8, outside F0013 scope, escalated to the operator) — owner: Operator with DevOps + Security Reviewer; follow-up: F0001-evidence-secret-redaction
- [low] Capture FactSlotService.resolve and document_dates mutate callers of the authorization gate in the KG symbol extractor or bindings (F0013-SEC-R7) — owner: Architect + framework maintainer; follow-up: framework symbol-extractor caller coverage, outside F0013
- [low] Hash-lock the CI host semantic-rdf extra installed by product-gates (F0013-SEC-R9 host half) — owner: DevOps; follow-up: CI supply-chain hardening backlog item, outside F0013

## Recommendation Disposition

All three open recommendations are non-blocking for F0013. Each is listed in canonical form under Findings → Open recommendations, with its severity, owner and follow-up.

- R8 (medium) is out-of-scope repository hygiene that predates F0013. It is escalated to the operator, who decides on rotation and redaction.
- R7 and the R9 host half are recorded follow-ups outside F0013.
- No high or critical item is open, so none requires PM mitigation acceptance.
- R1–R6, R10 and R11 are resolved, and the R9 Dockerfile half is resolved. The SEC-01 advisories are recorded at raw severity with their resolution evidence.

## Result

Result: PASS WITH RECOMMENDATIONS

No critical or high security finding is open on the F0013 surface at final head `1de6d090e6f459a0c67c395615bf5ff806249da6`. All four scan classes ran on that head with resolvable artifacts, and the dynamic suite passed 23/23. All seven stories pass security review. FR-SEC-01..05 and FR-PM-06 are closed by this review, including the SEC-01 raw-severity reclassification and the SEC-05 addendum. This verdict does not grant deployment, tenant activation, operator approval, ADR acceptance or feature closeout.

Reviewer: Claude / independent Security Reviewer
Date: 2026-12-14 (first pass at c7faf0c; re-reviews at 7ba736c and final head 1de6d09)
