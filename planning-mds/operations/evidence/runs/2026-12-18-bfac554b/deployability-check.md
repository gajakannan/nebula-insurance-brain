# Deployability Check — F0014 Document Profile model

- Run: `2026-12-18-bfac554b`
- Reviewer: Claude / DevOps
- Date: 2026-12-19
- Result: PASS WITH RECOMMENDATIONS

## Runtime changes

| Change | Effect | Evidence |
|---|---|---|
| Migration 0020 (six append-only tables, one deferred trigger, one nullable run column, one added job-failure reason) | Additive. Upgrades from base to head cleanly in every owned database. The downgrade refuses while F0014 rows exist. Existing rows are untouched (0017 preservation and 0009 reason restore tests) | `g2-engine-full-suite-final2.txt`, `g2-engine-restore-host.txt` |
| New workspace member `brain-documents` (engine), used by the API, worker and neuron submitter | The lock changes are additions only. No new service, container, port, environment variable or secret | `build-uv-lock-engine.txt`, `build-uv-lock-neuron.txt` |
| Neuron dev group gains `alembic==1.19.1` (the engine lock's version) | Validation-only; not a runtime dependency | `build-uv-lock-neuron-alembic.txt` |
| Neuron `filelock` floor raised to `>=4.3.0` (now 4.7.0; 30 advisories fixed) | SEC-01 rule after a lock change | `g2-uv-lock-neuron-filelock.txt`, `security/dependency-python-neuron*.txt` |
| CI: three-release `compile --check`, `validate-profile`, mypy over `brain-documents`, an F0014 PostgreSQL step with an 80% `brain_documents` coverage gate | `.github/workflows/ci-gates.yml` parses | `.github/workflows/ci-gates.yml` |
| Operator CLI: `--profile` replaced by declared-classification flags; package commands | Documented in the feature `GETTING-STARTED.md` | — |

## Container build and smoke

| Image | Build | Use |
|---|---|---|
| `brain-f0014-engine-head` | `g2-image-engine.txt`, rebuilt `g2-image-engine-rebuild.txt` | engine suites, compile checks, contracts |
| `brain-f0014-neuron-head` | `g2-image-neuron-final.txt` (after the filelock relock) | neuron suites |
| `brain-f0014-docling-head` | `g2-image-docling-final.txt` | Docling system libraries for in-container conversion (run-local, `artifacts/runtime/Dockerfile`) |
| `brain-f0014-node-head`, `brain-f0014-semantic-head` | `g2-image-node.txt`, `g2-image-semantic.txt` | AJV conformance and contract tests; RDF-backed validation tests |

Compose services stayed healthy throughout and were not recreated (`g1-*`).

## Runtime-blocked events (classified, restored, re-run unchanged)

- The neuron-validation image lacks `libxcb`, so Docling conversion failed. Restored with the run-local Docling layer and re-run unchanged.
- The restore suites call `docker` and the kg tests call `git`; neither binary is in the images. Both were re-run on the host.
- DNS was intermittent during image builds and scanner downloads. Each was retried with backoff, and every attempt is logged in `commands.log`.

## Recommendations (non-blocking)

- **DEV-F14-01 (low):** the committed `neuron-validation` stage has no Docling system libraries, so every feature run rebuilds a run-local layer. Fold `libgl1 libglib2.0-0 libgomp1 libxcb1` into the stage. Owner: DevOps; follow-up with the next feature that touches conversion.
- **DEV-F14-02 (low):** apply migration 0020 in each environment before deploying the new worker CLI. Jobs submitted by the old CLI are legacy payloads and remain processable.
