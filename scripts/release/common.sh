#!/bin/sh
# Shared configuration; never source the credentials file as shell code.
set -eu
SCRIPT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
ROOT=${CIVICLENS_RELEASE_ROOT:-$SCRIPT_ROOT}
cd "$ROOT"
ENV_FILE=${CIVICLENS_ENV_FILE:-$ROOT/.env}
export CIVICLENS_APP_PORT=${CIVICLENS_APP_PORT:-5173}
export CIVICLENS_OIDC_PORT=${CIVICLENS_OIDC_PORT:-8180}
export COMPOSE_PROJECT_NAME=${COMPOSE_PROJECT_NAME:-civiclens}
export FRONTEND_PUBLIC_ORIGINS="http://localhost:$CIVICLENS_APP_PORT,http://127.0.0.1:$CIVICLENS_APP_PORT"
APP_URL="http://localhost:$CIVICLENS_APP_PORT"
ISSUER="http://localhost:$CIVICLENS_OIDC_PORT/realms/civiclens"
compose() { docker compose --project-directory "$ROOT" --env-file "$ENV_FILE" -f "$ROOT/docker-compose.yml" "$@"; }
prerequisites() {
  for cmd in docker python3; do command -v "$cmd" >/dev/null || { echo "Missing prerequisite: $cmd" >&2; exit 1; }; done
  docker compose version >/dev/null || { echo 'Docker Compose v2 or newer is required.' >&2; exit 1; }
  docker info >/dev/null 2>&1 || { echo 'Start Docker Desktop and allow this terminal to access it.' >&2; exit 1; }
}
configured() {
  test -f "$ENV_FILE" || { echo 'Run ./scripts/release/setup.sh first.' >&2; exit 1; }
  compose config --quiet
}
