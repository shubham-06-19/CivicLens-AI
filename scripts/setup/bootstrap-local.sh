#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
mkdir -p experiments/vision/output/roads
touch .env
chmod 600 .env
ensure_secret() {
  key="$1"
  if ! grep -q "^${key}=[^[:space:]]" .env || grep -q "^${key}=generated-by-bootstrap$" .env; then
    value=$(openssl rand -hex 32)
    tmp=$(mktemp)
    awk -F= -v key="$key" '$1 != key || $2 != "generated-by-bootstrap" {print}' .env > "$tmp"
    printf '\n%s=%s\n' "$key" "$value" >> "$tmp"
    mv "$tmp" .env
    unset value
  fi
}
ensure_value() {
  key="$1" value="$2"
  if ! grep -q "^${key}=" .env; then printf '\n%s=%s\n' "$key" "$value" >> .env; fi
}
ensure_secret DATABASE_PASSWORD
ensure_secret KEYCLOAK_ADMIN_PASSWORD
ensure_secret PROCESSOR_CLIENT_SECRET
ensure_secret PROCESSOR_CALLBACK_SECRET
ensure_secret NUTRITION_SUBMISSION_KEY
ensure_secret SANITATION_SUBMISSION_KEY
ensure_secret DEV_ANALYST_PASSWORD
ensure_secret DEV_VIEWER_PASSWORD
ensure_value KEYCLOAK_ADMIN_USERNAME admin
ensure_value DEV_ANALYST_USERNAME civiclens-analyst
ensure_value DEV_VIEWER_USERNAME civiclens-viewer
printf '%s\n' 'Local development configuration is ready in ignored .env (permissions 600).'
