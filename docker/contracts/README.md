# Contract validation runtimes

F0011 uses the engine, Neuron and Node targets in `Dockerfile` for contract proof.
These images are build/test tools. They do not add an application deployment.

The build pins Python 3.14.4, uv 0.11.31 and Node 22.23.1. The workspace lockfiles
pin all dependencies, including the build-only model generator. Generation uses
the engine target so its tool versions match the release manifest.

From the repository root:

```sh
docker build -f docker/contracts/Dockerfile --target engine-validation -t brain-contracts-engine:local .
docker build -f docker/contracts/Dockerfile --target node-validation -t brain-contracts-node:local .
docker build -f docker/contracts/Dockerfile --target neuron-validation -t brain-contracts-neuron:local .
docker run --rm brain-contracts-engine:local
docker run --rm brain-contracts-node:local
docker run --rm brain-contracts-neuron:local
```

The default commands check generated-artifact freshness, run the JavaScript
decoder tests, and smoke the unchanged Neuron readers, respectively. CI also
joins the three consumers' case results and runs installation, corruption and
PostgreSQL integration proofs. See `.github/workflows/ci-gates.yml`.

F0013 adds the separate `semantic-validation` target for production-ontology and
teaching-example proof. It extends the engine validation image with only the
root project's pinned `semantic-rdf` tools: rdflib 7.1.4, pySHACL 0.30.1 and
OWL-RL 7.1.4. The deployed engine package dependency graph is unchanged. Its
healthcheck imports the engine and all three RDF tools; its default command runs
the strict semantic-RDF validator.

The tools and their full transitive set are installed with `--require-hashes`
from `docker/contracts/semantic-rdf-requirements.txt`, so the image rebuilds
identically. Regenerate that lock inside the `engine-validation` image, which
constrains it to the engine environment's installed versions:

```sh
docker run --rm --mount type=bind,src="$PWD",target=/app/brain brain-contracts-engine:local sh -c '
  uv pip freeze --python /opt/venvs/engine/bin/python | grep -E "^[A-Za-z0-9_.-]+==" > /tmp/c.txt &&
  printf "rdflib==7.1.4\npyshacl==0.30.1\nowlrl==7.1.4\n" > /tmp/in.txt &&
  uv pip compile /tmp/in.txt --constraint /tmp/c.txt --python /opt/venvs/engine/bin/python \
    --python-platform x86_64-unknown-linux-gnu --generate-hashes --no-header \
    -o /app/brain/docker/contracts/semantic-rdf-requirements.txt'
```

Keep the two-line provenance header and the top-level pins in the root
`semantic-rdf` extra in step with the lock.

```sh
docker build -f docker/contracts/Dockerfile --target semantic-validation -t brain-contracts-semantic:local .
docker run --rm brain-contracts-semantic:local
```

Live-source tests bind the repository at `/app/brain`. Cold-image reproducibility
checks omit that bind so the committed release files copied into the image are
tested. PostgreSQL qualification uses the existing disposable-test admin URL.
Backup/restore suites additionally need the existing host Docker CLI mounted
read-only and its daemon socket, with the socket's **container-side** group ID
added to the non-root validation user. When Docker Desktop cannot route an
isolated restore container's published loopback port, use the existing
`BRAIN_RESTORE_NETWORK` hook and put the parent validation container on that same
Compose bridge, resolving the admin database by `brain-postgres`. These are
local validation execution settings, not application deployment grants or secrets.

For an existing local environment, run the complete read-only stored-history
preflight before enabling candidate response guards. `scripts/contracts/environments.json`
names the actual local dev and shared integration databases; connection credentials
continue to come from the existing application Settings. Zero rows require the
signed QE/DevOps inventory accepted by `check_stored_fact_versions.py`.

Rollback restores the previous coherent contract package set and generated
snapshot. It never rewrites historical values or reinterprets persisted content.
F0011 adds no database migration. An old local clone must first apply the already
shipped migrations through 0015 using the normal migration procedure and a backup.
