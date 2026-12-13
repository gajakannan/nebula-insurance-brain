# F0013 Deployability Check

**Feature:** F0013 — Insurance Core GL ontology
**Run:** 2026-12-11-b713d54f
**Reviewer:** Codex / DevOps
**Date:** 2026-12-12
**Verdict:** PASS

## Runtime / Deployment Config Changes

- `.github/workflows/ci-gates.yml` checks both committed ontology releases in the engine validation container, builds the separate semantic validation target, executes F0013 module/RDF/example proofs, checks generated GL fixtures, and runs `test_f0013_gl_release.py` against PostgreSQL. The prior foundation check is retained in the container pair; existing unrelated checks remain. Final workflow parsing passes in `artifacts/test-results/devops-final-workflow-parse.txt`.
- `docker/contracts/Dockerfile` adds the non-root `semantic-validation` build/test target with only the root-declared pinned RDF tools: rdflib 7.1.4, pySHACL 0.30.1 and OWL-RL 7.1.4. Its healthcheck imports engine plus RDF tools; its default command runs strict semantic validation. `docker/contracts/README.md` documents live-source versus cold-image proof and the existing bridge/socket settings for isolated backup tests.
- No deployed service, application dependency, startup topology or production tenant activation is added. Release installation/activation remains the separately authorized existing ontology operation.

## Migrations / Rollback

F0013 adds no migration. Existing PostgreSQL release install/activation/rollback and immutable history are exercised in the QE-owned `artifacts/test-results/gl-passing-final.xml` (23 passing cases). Rollback appends the prior selection; recorded-release GL slots/versions retain their meaning. Deployment rollback restores the coherent prior code/contracts/release inputs without rewriting existing data.

## Env / Config Contract

No application environment variable, secret or local config key is added. Validation uses existing disposable-test admin settings. Docker Desktop restoration required its existing daemon, a read-only native CLI mount, the existing socket's container-side group 1001, and the existing `BRAIN_RESTORE_NETWORK` hook with a matching Compose bridge for isolated restore tests. Exact commands and recovery receipts are in `g1-runtime-preflight-supplement.md`; the three unchanged affected tests pass after restoration. Main PostgreSQL and identity containers were preserved. Only this run's explicitly captured leaked restore clone was removed.

## Manifest Boolean Cross-Check

Observed manifest scope agrees with delivered paths: `runtime_bearing=true` (engine/ontology), `deployment_config_changed=true` (workflow and validation Dockerfile), `frontend_in_scope=true` (generated frontend contracts; existing shell regression belongs to QE), and `security_sensitive_scope=false` (no new auth/identity/grant implementation). Security Reviewer remains explicitly required by the role matrix for commit-boundary review. DevOps is listed as required. Selected-field receipt: `artifacts/devops-final-scope-and-restored-proof.txt`.

## Build / Start / Smoke Results

Corrected final image `brain-f0013-semantic-remediated:2026-12-11-b713d54f` was built from frozen source using the existing engine lock and separate RDF target. Image ID is `sha256:2fb67a02fd16a5b70e63d425d2076b01220ca2df758dc06097b98cf14ee183d1`; user is `app` (UID 1000), with an import healthcheck. Build and identity evidence: `artifacts/devops-remediated-semantic-image-build.txt`, `artifacts/devops-remediated-image-metadata.txt`. The first image and initial report remain preserved as earlier-cycle evidence.

`artifacts/devops-no-bind-remediation-proof.json` records the actual corrected offline image job (`--network none`, no source bind mount, UID 1000). Every command exits 0:

| Check | Result | Measured elapsed seconds |
|---|---|---:|
| foundation/1 `compile --check` | PASS; original release `ontrel:sha256-3602b71f33d5283747e4545ccdc261ba1c3bfdf791a2893c9458b805011106c0` unchanged | 0.778746 |
| insurance-gl/1 `compile --check` | PASS; settled `ontrel:sha256-ca676e33bcae4e6654dd53c2a19ad09d748e8e6a710c61e83f631a1386cfe4bd` | 0.882567 |
| Generated production example `--check` | PASS; no stale output | 0.487987 |
| Structural semantic example checks | PASS; all authored boundary expectations | 0.559512 |
| Strict semantic RDF check | PASS; equivalence and exact/forbidden queries | 4.337337 |
| Three G3 regression cases in the built image | PASS; no source mount | 1.048598 |

Times are measured around each CLI process; no unsupported performance budget is asserted. The QE integration property `gl_install_seconds=0.05071644201234449` records actual install time in `artifacts/test-results/gl-passing-final.xml`; extracted receipt: `artifacts/devops-install-timing-receipt.txt`.

The corrected live-source example proof passes 95 tests with zero skips, scoped lint, generation, freshness, structural and strict RDF checks. It covers 32 authored boundary snapshots, production money values/lineage, policy inverse/minimums and exactly one owning account, supplied issuer-scoped policy numbers, existing kernel ISO currency membership, form edition distinctions, retained EX-GL outcomes and archive-safe generation. Evidence: `artifacts/test-results/examples-g3-remediation-validation.txt`, `artifacts/test-results/examples-g3-remediation.xml`, `artifacts/coverage/examples.json` and XML. Every F0013 story has its needed runtime/build delivery surface exercised; root QE owns the complete AC and coverage rollup.

## G3 Cycle 1 Repair Evidence

The three named regression tests first reproduce the reviewed missing checks in `artifacts/test-results/examples-g3-regressions-before.txt`/XML. The corrected policy context requires its term and exactly one owning account; a supplied policy number uses the existing identifier carrier and its issuer-qualified scheme while omission remains allowed; currency membership reads the exact kernel alphabetic resource. The current 95-test proof and the three packaged regressions pass. No engine, ontology, schema or future consumer boundary changed during this repair. `artifacts/examples-g3-source-freeze.json` records the corrected source hashes; `artifacts/devops-cycle-1-deployability.md` preserves the earlier DevOps report.

## Runtime Warnings

The RDF tools emit upstream rdflib/pyparsing deprecation warnings; all selected strict checks pass. Initial runtime failures and their unchanged retries remain visible in the run evidence. There is no unresolved runtime blocker and no deployability recommendation requiring acceptance.

## Result

**PASS** for all seven F0013 stories' deployability obligations. This is the DevOps role verdict; final code/security review, approval and PM closeout remain their ordered gates.
