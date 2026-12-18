#!/bin/sh
set -eu
. "$(dirname "$0")/common.sh"
prerequisites
configured
compose ps
python3 "$SCRIPT_ROOT/scripts/release/verify.py" --app-url "$APP_URL" --issuer "$ISSUER" --env-file "$ENV_FILE"
