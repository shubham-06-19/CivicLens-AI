#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
exec "${PYTHON:-python3}" "$ROOT/scripts/release/load-demo.py" \
  --app-url "http://localhost:${CIVICLENS_APP_PORT:-5173}" \
  --issuer "http://localhost:${CIVICLENS_OIDC_PORT:-8180}/realms/civiclens" \
  --env-file "${CIVICLENS_ENV_FILE:-${CIVICLENS_RELEASE_ROOT:-$ROOT}/.env}" "$@"
