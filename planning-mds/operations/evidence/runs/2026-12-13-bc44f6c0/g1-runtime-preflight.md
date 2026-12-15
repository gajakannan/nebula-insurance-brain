# Runtime Preflight — F0013 insurance-core-gl-ontology (drift-reconcile)

## Feature

- Feature ID: F0013
- Run ID: 2026-12-13-bc44f6c0 (rerun_of 2026-12-11-b713d54f)
- Date: 2026-12-13
- Reviewer: Claude / DevOps
- NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`

## Runtime Services / Containers / Jobs

The remediation needs the engine validation job and real PostgreSQL. The RM-07 hash-locked image also needs the `semantic-validation` stage, which is rebuilt at G2 from the committed head. No service, port, environment variable, secret or migration is added.

The validation image is `brain-f0013-engine:2026-12-13-bc44f6c0`, built in this run from `docker/contracts/Dockerfile` target `engine-validation` (Python 3.14.4, locked engine and contract-build dependencies). Validation bind-mounts the product root at `/app/brain`. G2 rebuilds the image after the remediation commit so that the final proof runs on a cold image of `head_ref`, which addresses FR-OPS-02.

## Command Evidence

| Command / purpose | Exit | Evidence |
|---|---:|---|
| `docker compose ps` | 0 | `artifacts/g1-compose-ps.txt` |
| Container health, plus PostgreSQL version, extensions and `SELECT 1` | 0 | `artifacts/g1-postgres-readiness.txt` |
| Build `engine-validation` image for this run | 0 | `artifacts/g1-engine-image-build.txt` |
| Live-source imports in the application runtime | 0 | `artifacts/g1-engine-imports.txt` |
| Application container to PostgreSQL `SELECT 1` (`--network host`) | 0 | `artifacts/g1-engine-postgres.txt` |

Two earlier attempts at the last two probes exited 127. They are recorded in `commands.log`; the cause was the shell's command-string quoting, not the runtime. They were re-run unchanged through a shell function and passed. No feature test, lint, compile or scan ran before this preflight.

## Health Status

| Service / job | Status | Notes |
|---|---|---|
| brain-postgres | healthy | PostgreSQL 18.6; age 1.8.0, vector 0.8.6, btree_gist 1.8 |
| brain-authentik-server | healthy | Up 2 days; not recreated |
| brain-authentik-worker | healthy | Up 2 days; not recreated |
| F0013 engine-validation job | ready | brain_ontology, brain_factslots, brain_domain, brain_persistence, psycopg, jsonschema, pytest and pytest_cov import |
| Engine-to-PostgreSQL network | ready | `[(1,)]` |

## Validation Entry Points

```text
docker run --rm --network host --mount type=bind,src={NEBULA_PRODUCT_ROOT},target=/app/brain brain-f0013-engine:2026-12-13-bc44f6c0 uv run --no-sync --project engine --group contract-build python -m pytest -c engine/pyproject.toml <tests>
```

Compose warns that `AUTHENTIK_SECRET_KEY` and `AUTHENTIK_BOOTSTRAP_PASSWORD` are unset in this shell. The healthy containers were reused and not recreated, so no secret was needed or logged.

## Result

**PASS**: the application validation runtime and PostgreSQL are ready.
