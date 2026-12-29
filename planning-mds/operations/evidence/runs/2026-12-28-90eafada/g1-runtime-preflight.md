# Runtime Preflight — F0018-canonical-commit-service-and-action-authorization run 2026-12-28-90eafada

## Feature

- Feature ID: F0018
- Run ID: 2026-12-28-90eafada
- Date: 2026-12-28
- Owner: Claude / DevOps
- NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`

## Runtime Services / Containers / Jobs

F0018 is runtime-bearing: it changes `engine/`, `neuron/`, two migrations and the runtime database roles.

- `brain-f0018-engine:2026-12-28-90eafada`: `engine-validation` target of `docker/contracts/Dockerfile`
- `brain-f0018-neuron:2026-12-28-90eafada`: `neuron-validation` target
- `brain-f0018-docling:2026-12-28-90eafada`: the neuron image plus `libgl1 libglib2.0-0 libgomp1 libxcb1`, the same test layer F0014 used
- `brain-f0018-pg`: throwaway PostgreSQL on `127.0.0.1:55432`, from the Compose image `brain-postgres:18-pgvector-age`

The proofs do not use the Compose database `brain-postgres`. The integration fixtures truncate fact tables in the database they are given, and migration 0022 creates cluster-wide roles, so both need a separate cluster. The throwaway server runs with `fsync=off`, which speeds up tests and does not change transaction or crash-of-client semantics.

## Command Evidence

| Command / purpose | Exit | Evidence |
|---|---:|---|
| Start Docker Desktop (it was not running) | 0 | Docker server 29.6.2 |
| Build the engine validation image | 0 | `artifacts/g1-engine-image-build.txt` |
| Build the neuron validation image | 0 | `artifacts/g1-neuron-image-build.txt` |
| Compose status, PostgreSQL version, extensions, Alembic head | 0 | `artifacts/g1-postgres-readiness.txt` |
| Engine imports and database connection | 0 | `artifacts/g1-engine-probe.txt` |
| Neuron imports and database connection | 0 | `artifacts/g1-neuron-probe.txt` |

## Health Status

| Service | Status | Notes |
|---------|--------|-------|
| brain-f0018-pg | ready | PostgreSQL 18.6; age 1.8.0, vector 0.8.6, btree_gist 1.8; Alembic 0020 |
| brain-postgres | healthy | Not used by proofs; not migrated |
| brain-authentik-server, brain-authentik-worker | healthy | Not recreated |
| Engine and neuron validation jobs | ready | Imports pass |

## Baseline before any code change

| Suite | Result |
|---|---|
| Engine (packages, API, integration, security, contract) | 2527 passed, 3 failed |
| Neuron | 303 passed, 35 skipped |

The three engine failures are the backup and restore tests. They call the `docker` command, which the container does not have. F0014 recorded the same limit and ran them on the host; this run does the same at G2.

The first neuron baseline failed with `ImportError: libxcb.so.1`. It was classified as runtime-blocked, the test layer above was added, and the same tests then passed without a code change.

## Restore Steps If Unavailable

Start Docker Desktop, then `docker start brain-f0018-pg`. If that container is gone, recreate it and run `alembic upgrade head` in the engine image.

## Result

PASS
