#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 - <<'PY'
from pathlib import Path
import os
import secrets
p = Path(".env")
if not p.is_file():
    raise SystemExit("Run scripts/setup/bootstrap-local.sh first")
if any(line.startswith("CIVICLENS_LLM_SERVICE_TOKEN=") for line in p.read_text().splitlines()):
    print("Local inference token already configured")
    raise SystemExit(0)
with p.open("a") as f:
    f.write("\nCIVICLENS_LLM_SERVICE_TOKEN=" + secrets.token_hex(32) + "\n")
os.chmod(p, 0o600)
PY
