# Reproducible F0011 validation/build runtimes; these are not deployed services.
# Base images are pinned by tag and index digest (F0013 SEC-R9, run 2026-12-13-bc44f6c0).
FROM ghcr.io/astral-sh/uv:0.11.31@sha256:ecd4de2f060c64bea0ff8ecb182ddf46ba3fcccdc8a60cfdbaf20d1a047d7437 AS uv
FROM python:3.14.4-slim@sha256:2ca02f32b4d9d893863367ce07ec1972819f476dd38d8612f2a9cb6a41cbb727 AS engine-validation
COPY --from=uv /uv /uvx /usr/local/bin/
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /app/brain /opt/venvs \
    && chown app:app /app/brain /opt/venvs
ENV UV_PYTHON_DOWNLOADS=never XDG_CACHE_HOME=/tmp/cache PYTHONDONTWRITEBYTECODE=1
WORKDIR /app/brain
COPY --chown=app:app . .
USER app

ENV UV_PROJECT_ENVIRONMENT=/opt/venvs/engine
RUN uv sync --project engine --group contract-build --locked
HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
    CMD uv run --no-sync --project engine --group contract-build python -c "import jsonschema,pydantic,datamodel_code_generator"
CMD ["uv", "run", "--no-sync", "--project", "engine", "--group", "contract-build", "python", "scripts/contracts/generate.py", "--check"]

# F0013 teaching/module proofs use the separately declared planning RDF tools.
# Keep these out of the deployed engine package dependency graph. The full
# transitive set is hash-locked so the image rebuilds identically (F0013 RM-07).
FROM engine-validation AS semantic-validation
RUN uv pip install --python /opt/venvs/engine/bin/python --require-hashes \
    -r docker/contracts/semantic-rdf-requirements.txt
HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
    CMD uv run --no-sync --project engine --group contract-build python -c "import brain_ontology,rdflib,pyshacl,owlrl"
CMD ["uv", "run", "--no-sync", "--project", "engine", "--group", "contract-build", "python", "scripts/validation/validate_semantic_rdf.py", "--require"]

FROM python:3.14.4-slim@sha256:2ca02f32b4d9d893863367ce07ec1972819f476dd38d8612f2a9cb6a41cbb727 AS neuron-validation
COPY --from=uv /uv /uvx /usr/local/bin/
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /app/brain /opt/venvs \
    && chown app:app /app/brain /opt/venvs
ENV UV_PYTHON_DOWNLOADS=never XDG_CACHE_HOME=/tmp/cache PYTHONDONTWRITEBYTECODE=1
WORKDIR /app/brain
COPY --chown=app:app . .
USER app
ENV UV_PROJECT_ENVIRONMENT=/opt/venvs/neuron
RUN uv sync --project neuron --locked
HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
    CMD uv run --no-sync --project neuron python -c "import brain_contracts,brain_content"
CMD ["uv", "run", "--no-sync", "--project", "neuron", "python", "-m", "pytest", "neuron/tests/integration/test_f0011_shared_bundle.py", "-q"]

FROM node:22.23.1-slim@sha256:6c74791e557ce11fc957704f6d4fe134a7bc8d6f5ca4403205b2966bd488f6b3 AS node-validation
ENV XDG_CACHE_HOME=/tmp/cache COREPACK_HOME=/tmp/corepack PNPM_HOME=/tmp/pnpm COREPACK_DEFAULT_TO_LATEST=0
WORKDIR /app/brain
COPY --chown=node:node . .
USER node
RUN corepack prepare pnpm@12.21.0 --activate && corepack pnpm --dir experience install --frozen-lockfile --store-dir /tmp/pnpm-store
HEALTHCHECK --interval=10s --timeout=5s --retries=3 CMD node -e "if (+process.versions.node.split('.')[0] < 22) process.exit(1)"
CMD ["corepack", "pnpm", "--dir", "experience", "contracts:test"]
