# F0013 Deployability Check — run 2026-12-13-bc44f6c0

**Feature:** F0013 — Insurance Core GL ontology
**Run:** 2026-12-13-bc44f6c0 (drift-reconcile; rerun_of 2026-12-11-b713d54f)
**Reviewer:** Claude / DevOps
**Date:** 2026-12-13
**Verdict:** PASS

## Runtime / Deployment Config Changes

Every image used for the final proof was built from `git archive 1de6d09`, the final committed head, not the working tree. The full engine suite ran on the `7ba736c` image, which differs only in a workflow file no test reads (`artifacts/g2-image-{engine,semantic,node,neuron}.txt`). This closes FR-OPS-02: run `2026-12-11-b713d54f` proved an image built from a pre-follow-up worktree, with no SHA.

| Change | Purpose | Proof |
|---|---|---|
| `.github/workflows/ci-gates.yml`, `kg-reproducibility.yml`: top-level `permissions: contents: read` | Least privilege (FR-SEC-04). No job writes to the repository, and both repositories are public | YAML parse; branch CI run before merge |
| Every action pinned to a commit SHA, with the tag as a comment (checkout, setup-python, setup-node, setup-uv, pnpm/action-setup, upload-artifact) | Supply chain (FR-SEC-04) | `gh api repos/<action>/commits/<tag>` resolution recorded in `commands.log` |
| `persist-credentials: false` on all 8 checkouts | No job runs git network commands (grep shows none) | Workflow review |
| `-e BRAIN_REQUIRE_POSTGRES=1` on the F0011 and F0013 containerised PostgreSQL steps | Required proofs cannot pass with every test skipped (FR-CR-06) | `artifacts/g2-pg-required-*.txt`: unset skips, set fails |
| Host-Python `compile --check` for foundation and insurance-gl restored in `runtime-suites`, in its own `UV_PROJECT_ENVIRONMENT=.venv-py313` with `--python 3.13`, looped over both releases (CR-R1, CR-R8) | Minimum-interpreter proof (FR-OPS-06) | `artifacts/build-host-py313-recompile.txt` (Python 3.13.14, both pass) |
| `docker/contracts/Dockerfile` `semantic-validation`: `uv pip install --require-hashes -r docker/contracts/semantic-rdf-requirements.txt` | Reproducible RDF tool set (FR-OPS-04, FR-SEC-03) | `artifacts/g2-image-semantic.txt` (7 hash-checked installs), RDF gate and example byte identity |
| `docker/contracts/README.md` | Documents how to regenerate the lock; the lock's provenance comments match that command (CR-R4) | Re-run reproduces the lock body |
| Dockerfile bases pinned as `tag@sha256:<index digest>` (uv 0.11.31, python 3.14.4-slim, node 22.23.1-slim) | Supply chain (SEC-R9) | `docker buildx imagetools inspect` resolution in `commands.log`; build logs resolve each `@sha256`; `check_pins.py` passes |
| `scripts/contracts/installed_probe.py` | Installed wheel and sdist must load the packaged ISO minor units (FR-OPS-05) | `artifacts/g2-installed-probe.txt` (`iso4217_minor_units: 178`, both formats) |

The pin check is clean: `python3 scripts/dev/check_pins.py` reports all image references pinned. The new `FROM engine-validation AS semantic-validation` stage alias is accepted by the PR #85 validator fix (FR-OPS-03). This run reviewed that fix on the committed head.

## Migrations / Rollback

None. There is no DDL or data migration. Reverting the remediation is a plain git revert. The release bytes of `foundation@1` and `insurance-gl@1` are byte-identical (`artifacts/g2-compile-check-*.txt`).

## Env / Config Contract

No new runtime environment variable, service, port, job or secret. `BRAIN_REQUIRE_POSTGRES` is a test-harness switch, set only in CI, and unset by default, which keeps the local skip convention.

## Manifest Boolean Cross-Check

`deployment_config_changed=true` (workflows, Dockerfile). `runtime_bearing=true` (engine source). `frontend_in_scope=true` (the generated experience contracts are re-verified; they are unchanged in this run). `security_sensitive_scope=true`, raised from false (FR-SEC-02).

## Build / Start / Smoke Results

| Check | Result | Evidence |
|---|---|---|
| Four head images build | pass | `artifacts/g2-image-*.txt` |
| `generate.py --check` (131 artifacts) | pass | `artifacts/g2-contracts-generate-check.txt` |
| Release `compile --check` ×2 | pass | `artifacts/g2-compile-check-*.txt` |
| Semantic image default command (strict RDF gate) | 0 findings | `artifacts/g2-semantic-rdf-require.txt` |
| Node contract tests and AJV | pass, 604/0 | `artifacts/g2-node-*.txt` |
| Neuron shared bundle | 8 passed | `artifacts/g2-neuron-shared-bundle.txt` |
| Install smoke, then offline probe | pass | `artifacts/g2-install-smoke.txt`, `artifacts/g2-installed-probe.txt` |
| Compose stack health | healthy | `g1-runtime-preflight.md` |

## Runtime Warnings

Compose warns that the authentik secret variables are unset in this shell. The running containers were reused and not recreated. The validation images contain no Docker CLI, so the three backup/restore tests run on the host (see `test-execution-report.md`).

## Result

PASS. The CI workflow changes are proven locally where possible. The branch CI run is pending until the operator agrees to push.
