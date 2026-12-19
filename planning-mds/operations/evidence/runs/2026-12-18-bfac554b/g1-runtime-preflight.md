# Runtime Preflight — F0014 document-profile-model (clean)

## Feature

- Feature ID: F0014
- Run ID: 2026-12-18-bfac554b
- Date: 2026-12-18
- Reviewer: Claude / DevOps
- NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`

## Runtime Services / Containers / Jobs

F0014 is runtime-bearing. It touches `engine/` (compiler, migration 0020, services, routes) and `neuron/` (submitter, worker), so it needs both validation jobs and real PostgreSQL. No service, port, environment variable or secret is added. Migration 0020 is applied to the Compose database at G2.

The validation images were built in this run from `docker/contracts/Dockerfile`, with the product root bind-mounted at `/app/brain`:

- `brain-f0014-engine:2026-12-18-bfac554b` (target `engine-validation`, Python 3.14.4, locked engine workspace)
- `brain-f0014-neuron:2026-12-18-bfac554b` (target `neuron-validation`, locked neuron workspace including Docling)

The new `brain-documents` workspace member changes both lock files. G2 therefore rebuilds both images from the committed head, so the final proof runs on cold images of `head_ref`.

## Command Evidence

| Command / purpose | Exit | Evidence |
|---|---:|---|
| `docker compose ps` | 0 | `artifacts/g1-compose-ps.txt` |
| Container health; PostgreSQL version, extensions, `SELECT 1`, `alembic_version` | 0 | `artifacts/g1-postgres-readiness.txt` |
| Build `engine-validation` image | 0 | `artifacts/g1-engine-image-build.txt` |
| Engine live-source imports (ontology, persistence, worker, jobs, api, security, psycopg, jsonschema, pytest, pytest-cov) | 0 | `artifacts/g1-engine-imports.txt` |
| Engine container to PostgreSQL (`--network host`) | 0 | `artifacts/g1-engine-postgres.txt` |
| Build `neuron-validation` image | 0 | `artifacts/g1-neuron-image-build.txt` |
| Neuron live-source imports (ingestion, extraction, interpretation, worker, jobs, persistence, content, docling, pytest) | 0 | `artifacts/g1-neuron-imports.txt` |
| Neuron container to PostgreSQL | 0 | `artifacts/g1-neuron-postgres.txt` |

The first readiness probe exited 2 because the database has no `postgres` role. It was re-run as the `brain` role and passed. Both attempts are in `commands.log`. No feature test or lint ran before these probes.

## Health Status

| Service / job | Status | Notes |
|---|---|---|
| brain-postgres | healthy | PostgreSQL 18.6; age 1.8.0, vector 0.8.6, btree_gist 1.8; Alembic head `0019` |
| brain-authentik-server | healthy | Up 7 days; not recreated |
| brain-authentik-worker | healthy | Up 7 days; not recreated |
| F0014 engine-validation job | ready | imports pass |
| F0014 neuron-validation job | ready | imports pass |
| Container-to-PostgreSQL network | ready | `[(1,)]` from both images |

## Validation Entry Points

```text
docker run --rm --network host --mount type=bind,src={NEBULA_PRODUCT_ROOT},target=/app/brain brain-f0014-engine:2026-12-18-bfac554b uv run --no-sync --project engine python -m pytest -c engine/pyproject.toml <tests>
docker run --rm --network host --mount type=bind,src={NEBULA_PRODUCT_ROOT},target=/app/brain brain-f0014-neuron:2026-12-18-bfac554b uv run --no-sync --project neuron python -m pytest -c neuron/pyproject.toml <tests>
```

Compose warns that `AUTHENTIK_SECRET_KEY` and `AUTHENTIK_BOOTSTRAP_PASSWORD` are unset in this shell. The healthy containers were reused and not recreated, so no secret was needed or logged.

## Result

**PASS**: both application validation runtimes and PostgreSQL are ready.
