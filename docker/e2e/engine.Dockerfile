# Engine for the F0021 e2e stack: the same locked workspace the validation images use, run as
# the API. Test composition only (docker-compose.e2e.yml); not a production image (F0026).
FROM ghcr.io/astral-sh/uv:0.11.31 AS uv
FROM python:3.14.4-slim
COPY --from=uv /uv /uvx /usr/local/bin/
RUN useradd --create-home --uid 1000 app && mkdir -p /app/brain /opt/venvs \
    && chown app:app /app/brain /opt/venvs
ENV UV_PYTHON_DOWNLOADS=never XDG_CACHE_HOME=/tmp/cache PYTHONDONTWRITEBYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venvs/engine
WORKDIR /app/brain
COPY --chown=app:app . .
USER app
RUN uv sync --project engine --locked
# F0018: the API never holds the migration login. scripts/e2e/run.sh migrates in a one-off
# container of this image before it starts the API.
CMD ["uv", "run", "--no-sync", "--project", "engine", "uvicorn", "brain_api.app:app", "--host", "0.0.0.0", "--port", "8100"]
