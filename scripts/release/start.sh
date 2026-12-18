#!/bin/sh
set -eu
. "$(dirname "$0")/common.sh"
prerequisites
configured
case "${1:-}" in
  '') compose up -d --build --wait --wait-timeout 300 ;;
  --no-build) compose up -d --no-build --wait --wait-timeout 300 ;;
  *) echo 'Usage: start.sh [--no-build]. Use cached images only when built for these ports.' >&2; exit 2 ;;
esac
printf 'CivicLens: %s\nIdentity issuer: %s\n' "$APP_URL" "$ISSUER"
