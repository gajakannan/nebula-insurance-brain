# Frontend Development Dependency Maintenance

Status: RESOLVED. Finding: F0013-SEC-01. Completed: 2026-12-12T22:40:25-05:00.

The operator requested immediate maintenance of the five existing development-tool advisories discovered during F0013 review. This is separate repository maintenance after the feature's approved completion. The proposed December 19 target is superseded by this completed work.

## Changes

Only experience/pnpm-lock.yaml changes in the dependency implementation. Existing dependency ranges, direct dependency versions, package.json, pnpm-workspace.yaml, package-manager lock data and all other package resolutions are unchanged. No overrides, audit suppression or application/runtime code changes were introduced.

| Transitive dependency | Before | After | Existing parent |
|---|---|---|---|
| cross-spawn | 7.0.6 | 7.1.2 | ESLint |
| ws | 8.21.3 | 8.23.2 | jsdom / Vitest |
| minimatch | 11.0.9 | 11.0.12 | TypeScript ESLint |

The selected compatible versions contain the published fixes for [cross-spawn command injection](https://github.com/advisories/GHSA-w3gc-668g-rf8f), [ws automatic-pong memory exhaustion](https://github.com/advisories/GHSA-37g9-w4hg-h9qr), and [minimatch matcher-cache poisoning](https://github.com/advisories/GHSA-3924-r96c-gp9w). All five original advisory IDs and severities remain in artifacts/audit-before.json.

## Verification

The repository's node-validation Docker target was rebuilt with Node 22.23.1, pinned pnpm 12.21.0, a frozen lockfile install, and non-root node user. Actual image identity is recorded in artifacts/node-image-identity.txt. These results use the fresh image's installed dependencies, not stale local node_modules.

| Check | Result | Evidence |
|---|---|---|
| Baseline full audit | Five advisories: one critical, three high, one low | artifacts/audit-before.json |
| Updated lockfile audit | Zero advisories | artifacts/audit-after.json |
| Fresh image build / frozen install | PASS | artifacts/node-image-build.txt |
| Fresh installed dependency audit | Zero advisories across 442 dependency entries | artifacts/audit-installed.json |
| ESLint | PASS; zero errors, four preexisting generated-coverage warnings | artifacts/lint.txt |
| TypeScript / Vite production build | PASS; preexisting chunk-size advisory | artifacts/build.txt |
| Application Vitest | 60 passing tests in eight files; existing React act warnings | artifacts/tests.txt |
| Contract runtime tests | 19 passing, zero failed/skipped | artifacts/contract-tests.txt |
| Semantic lockfile scope | Exactly three package upgrades; all other resolutions unchanged | artifacts/lockfile-scope-verification.json |
| Whitespace | PASS | artifacts/update-whitespace-check.txt |

Validation ran in the project's Linux container. Windows-specific exploit paths were not executed; the installed package upgrades and clean full advisory audit establish the remediation against the published affected-version ranges.

## Follow-up Closure

F0013-SEC-01 is resolved by this maintenance, not deferred to December 19. The original F0013 approval, archived story signoffs, scan and closeout reports remain historical records of what was reviewed then. Its evidence README links to this later resolution. Machine-readable closure: resolution.json. Exact commands and exit codes: commands.log. No additional maintenance deadline is set.

## Knowledge-Graph Verification

Checked after the dependency maintenance on operator request. `compile.py --check` passes: authored kg-source matches the generated projections and tracker regions. `validate.py --check-reproducible` passes compilation and Git policy checks. A separate `validate.py --check-symbols --check-decisions --check-drift --check-orphans` passes with 7,573 bound symbols, 39 decision markers and zero orphan nodes. Existing overlapping-binding notices and unused declared edge-type warnings are advisory.

The lockfile update introduces no new capability, symbol, decision or shared semantic, so no authored kg-source change is needed. Check outputs are artifacts/kg-source-compile-check.txt, kg-comprehensive-check.txt and kg-integrity-check.txt. The final plain validation, including coverage-report freshness, is recorded in artifacts/kg-final-validation.txt.

## Pull Request Publication Check

The complete proposed PR snapshot was scanned before publishing, including feature evidence. The default scanner flagged 70 generic-key matches in four generated metadata/receipt files; all 70 values were independently recomputed as SHA-256 file-content digests from current bytes or the recorded pre-build Git baseline. A reviewed scan retains all default rules and narrowly allows only those exact 39 digest values in those four files. No credential finding remains. Evidence: artifacts/pr-secrets-triage.json, pr-gitleaks-content-digests.toml and pr-staged-secrets-reviewed.txt. Raw findings remain in the original SARIF report.

## PR CI Follow-up

The initial PR checks exposed two typing issues, internal Docker-stage alias handling in the image-pin validator, and insufficient Git checkout history for evidence reconciliation. These are corrected and locally verified; see [CI follow-up](ci-followup.md) for exact scope, current coverage, source bindings and retained initial diagnostics.
