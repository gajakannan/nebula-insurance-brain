#!/usr/bin/env bash
# F0021-S0009: bring up the e2e stack from clean volumes, seed it, run the Playwright suite in
# every configured browser project, then tear everything down (unless --keep).
#   scripts/e2e/run.sh [--keep] [playwright args...]
set -euo pipefail
cd "$(dirname "$0")/../.."

KEEP=0
if [ "${1:-}" = "--keep" ]; then KEEP=1; shift; fi

export AUTHENTIK_SECRET_KEY="${AUTHENTIK_SECRET_KEY:-$(openssl rand -hex 32)}"
export AUTHENTIK_BOOTSTRAP_PASSWORD="${AUTHENTIK_BOOTSTRAP_PASSWORD:-$(openssl rand -hex 16)}"
KEY="$(openssl rand -base64 32)"
export BRAIN_SESSION_KEYS="${BRAIN_SESSION_KEYS:-e2e1:${KEY}}"
COMPOSE=(docker compose -f docker-compose.e2e.yml)

cleanup() { if [ "$KEEP" = 0 ]; then "${COMPOSE[@]}" down -v --remove-orphans >/dev/null 2>&1 || true; fi; }
trap cleanup EXIT
"${COMPOSE[@]}" down -v --remove-orphans >/dev/null 2>&1 || true
"${COMPOSE[@]}" up -d --build

echo "waiting for authentik (first boot applies migrations and the blueprint)..."
for _ in $(seq 1 120); do
  if curl -fsS http://localhost:9010/application/o/brain/.well-known/openid-configuration >/dev/null 2>&1; then break; fi
  sleep 5
done
curl -fsS http://localhost:9010/application/o/brain/.well-known/openid-configuration >/dev/null
for _ in $(seq 1 60); do
  if curl -fsS http://localhost:8101/openapi.json >/dev/null 2>&1; then break; fi
  sleep 2
done
curl -fsS http://localhost:8101/openapi.json >/dev/null

"${COMPOSE[@]}" exec -T engine sh -c 'cd /app/brain && uv run --no-sync --project engine python scripts/e2e/seed.py' \
  | tail -n 1 > experience/e2e/.seed.json

{
  echo "authentik: $(docker image inspect authentik/server:2026.2.0 --format '{{.Id}}' | cut -c1-19) (2026.2.0)"
  echo "playwright: $(cd experience && pnpm exec playwright --version)"
} > experience/e2e/.versions.txt

cd experience
pnpm build
pnpm exec playwright test "$@"
