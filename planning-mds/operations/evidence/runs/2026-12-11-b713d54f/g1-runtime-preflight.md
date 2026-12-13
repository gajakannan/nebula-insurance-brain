# Runtime Preflight — F0013 insurance-core-gl-ontology

## Feature

- Feature ID: F0013
- Run ID: 2026-12-11-b713d54f
- Date: 2026-12-11; completed 2026-12-12T01:30:05Z
- Reviewer: Codex / DevOps
- NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`

## Runtime Services / Containers / Jobs

F0013 needs the engine validation job and real PostgreSQL for ontology compilation, predicate/answer tests and release lifecycle proofs. It adds no deployed service, route, screen, model call or migration. Existing authentik services were checked as part of Compose readiness; the new feature introduces no identity configuration.

The application validation image is `brain-f0013-engine:2026-12-11-b713d54f`, built from the existing `docker/contracts/Dockerfile` target `engine-validation` with locked engine/contract-build dependencies, Python 3.14.4, uv 0.11.31 and non-root `app` user. Bind-mount the live product root at `/app/brain` so validation uses current source instead of the image's pre-implementation snapshot.

## Command Evidence

All commands are recorded in `commands.log`; the corresponding durable files are under this run's `artifacts/`.

| Command / purpose | Exit | Evidence |
|---|---:|---|
| Initial `docker compose ps`, then outside-sandbox retry | 1 | `artifacts/devops-compose-ps.txt`; `artifacts/devops-compose-ps-escalated.txt` |
| Installed Windows Docker client version: daemon named pipe absent | 1 | `artifacts/devops-windows-docker-version-escalated.txt` |
| `docker.exe desktop start --timeout 60` | 0 | `artifacts/devops-runtime-start.txt` |
| Same `docker compose ps` after restoration | 0 | `artifacts/devops-compose-ps-healthy.txt` |
| Inspect PostgreSQL/authentik health | 0 | `artifacts/devops-container-health.txt` |
| PostgreSQL version, required extensions and SELECT 1 | 0 | `artifacts/devops-postgres-readiness.txt` |
| Old validation image import probe | 1 | `artifacts/devops-old-image-import.txt` |
| Build current engine-validation image | 0 | `artifacts/devops-engine-image-build.txt` |
| Repeat imports in restored application runtime | 0 | `artifacts/devops-engine-imports.txt` |
| Application container to PostgreSQL SELECT 1 | 0 | `artifacts/devops-engine-postgres.txt` |

These are runtime readiness/build probes. No feature test, lint, compilation, conformance or security scan was run before this preflight was restored.

## Health Status

| Service / job | Status | Notes |
|---|---|---|
| brain-postgres | healthy | PostgreSQL 18.6; AGE 1.8.0, vector 0.8.6, btree_gist 1.8; SQL probe passes |
| brain-authentik-server | healthy | Existing container restored with Docker Desktop |
| brain-authentik-worker | healthy | Existing container restored with Docker Desktop |
| F0013 engine-validation job | ready | Live-source imports of brain_ontology, brain_factslots, psycopg, jsonschema, pydantic, pytest and pytest_cov pass |
| Engine-to-PostgreSQL network | ready | Container SELECT 1 returns `(1,)` with `--network host` |

## Validation Entry Points

From the canonical product root, use Docker socket access outside the sandbox:

```text
docker run --rm --network host --mount type=bind,src=/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain,target=/app/brain brain-f0013-engine:2026-12-11-b713d54f uv run --no-sync --project engine --group contract-build python -m pytest -c engine/pyproject.toml <feature tests>
docker run --rm --network host --mount type=bind,src=/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain,target=/app/brain brain-f0013-engine:2026-12-11-b713d54f uv run --no-sync --project engine --group contract-build python -m brain_ontology.cli --root /app/brain compile --check ontology/releases/foundation/1/release.yaml
```

PostgreSQL proofs must pass the repository's documented disposable-test admin URL using `BRAIN_MIGRATION_ADMIN_URL`; the preflight verified connectivity but did not mutate the development database. Select the exact suites from the AC-to-test map. Use the same container for source generation, lint and typing; no host fallback is needed.

## Restore Steps If Unavailable

Initial failures were runtime-blocked. Docker Desktop was stopped, leaving the WSL integration shim without an engine. Starting the installed desktop runtime restored the existing containers and socket. The old F0011 image had no installed ontology package, so the current engine-validation target was built and the same import probe passed. No feature code changed to repair those failures; no volumes were deleted and no unrelated stack was recreated.

Compose inspection warns that `AUTHENTIK_SECRET_KEY` and `AUTHENTIK_BOOTSTRAP_PASSWORD` are unset in this shell. Existing healthy containers were reused; they were not recreated with blank values. F0013 requires no new secret or environment variable. A future cold recreation must follow the existing local runtime instructions and supply the existing secrets without logging them.

## Result

**PASS** — required application validation runtime and PostgreSQL are restored and ready. G1 gate execution remains with the feature orchestrator.
