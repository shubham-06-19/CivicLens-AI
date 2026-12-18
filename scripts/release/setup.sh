#!/bin/sh
set -eu
. "$(dirname "$0")/common.sh"
prerequisites
python3 "$SCRIPT_ROOT/scripts/release/configure.py" "$ROOT" "$ENV_FILE"
compose config --quiet
printf 'Configuration ready. Application: %s\nIssuer: %s\n' "$APP_URL" "$ISSUER"
printf 'Keep %s private; existing values were preserved.\n' "$ENV_FILE"
