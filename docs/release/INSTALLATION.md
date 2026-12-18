# Local installation

## Prerequisites and boundaries

Use Docker Engine/Desktop with Compose v2+ (`up --wait` support), Python 3.9+ and a trusted ARM64 or x86-64 host. Git is needed to create a source archive, not to run an extracted archive. No Java, Node, geospatial packages or AI model installation is required on the host. Initial builds/pulls and demo downloads need internet access. PostGIS 17/3.5 runs as `linux/amd64`; enable emulation on ARM64. Other supported images run natively.

The previous benchmark used a 16 GiB host and roughly 7.75 GiB allocated to Docker. That is the tested configuration, not a proven minimum. Keep free disk for images, build layers and persistent volumes. Base mode has no mandatory models or paid/provider APIs.

## Standard startup

```sh
./scripts/release/setup.sh
./scripts/release/start.sh
./scripts/release/load-demo.sh --download-inputs
./scripts/release/verify.sh
```

Setup checks daemon/Compose, architecture and port availability; permits ports already owned by the selected project; generates missing local secrets; preserves existing values and provider credentials; creates an empty optional Roads input directory; and validates Compose without printing resolved secrets. `.env` is private (0600). Repeated setup does not rotate credentials. Duplicate keys fail with a local correction message. Start builds and waits up to 300 seconds for health. `start.sh --no-build` reuses images already built for the selected issuer/ports; it is not the clean-install path.

The application uses http://localhost:5173 and issuer http://localhost:8180/realms/civiclens. Only IPv4 loopback ports are exposed. Database, processor and optional inference remain private. Read analyst/viewer logins privately from `.env`; the loader writes its separate reviewer login beside the state as `state.reviewer.env`. Never paste credential files into issue reports.

## Isolated/custom installation

Export the same configuration before **all** release commands:

```sh
export COMPOSE_PROJECT_NAME=civiclens-evaluator
export CIVICLENS_APP_PORT=15174
export CIVICLENS_OIDC_PORT=18181
./scripts/release/setup.sh
./scripts/release/start.sh
./scripts/release/load-demo.sh --state outputs/evaluator/state.json --download-inputs
./scripts/release/verify.sh
./scripts/release/stop.sh
```

Optional `CIVICLENS_RELEASE_ROOT` selects another extracted checkout and `CIVICLENS_ENV_FILE` selects its credentials file. No owner-specific paths are required. The loader separately accepts `--app-url`, `--issuer`, `--env-file`, `--input-root` and `--state`. Keep a distinct state per installation. Release scripts configure explicit callback origins; do not add wildcards. Port changes require rebuilding the frontend because its issuer is a build argument. Do not reuse a project name belonging to another installation.

## Shutdown and restart

`stop.sh` uses Compose **stop**, preserving containers as well as database/artifact volumes. Restart with `start.sh --no-build` when images/configuration are unchanged. Do not use `down -v`, prune volumes or remove working containers. The local Keycloak development identity store is in its container; removing/recreating that container can lose generated reviewer identities even if PostgreSQL data survives. This is an explicit local-release limitation. Back up data and identity state before upgrades; no production upgrade/backup automation is claimed.

## Optional local Qwen

Not required for the demo. Use only the pinned Qwen file; the older `fetch-intelligence-models.py` also downloads the excluded visual models and is **not** the release quickstart. Existing verified files can be reused. From the checkout:

```sh
python3 -m venv .venv-model-setup
.venv-model-setup/bin/python -m pip install 'huggingface_hub==0.36.2'
.venv-model-setup/bin/python - <<'PY'
from pathlib import Path
import hashlib
from huggingface_hub import hf_hub_download
path = Path('models/llm/qwen2.5-1.5b-instruct-q4_k_m.gguf')
if not path.exists():
    hf_hub_download('Qwen/Qwen2.5-1.5B-Instruct-GGUF',
        path.name, revision='91cad51170dc346986eccefdc2dd33a9da36ead9', local_dir=path.parent)
assert hashlib.sha256(path.read_bytes()).hexdigest() == '6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
print('Pinned Qwen checksum verified')
PY
./scripts/setup/bootstrap-intelligence.sh
docker compose -f docker-compose.yml -f docker-compose.intelligence.yml up -d --build --wait
```

Use the same file pair for `ps`, `logs` and `stop` in this optional profile, and preserve any custom environment/port configuration. The private service uses llama-cpp-python 0.3.16, a generated bearer token and a 3 GiB limit. Invalid/unavailable inference falls back to deterministic answers. This packaging session did not download or rerun optional inference. Prior verification and restrictions: [model deployment](../deployment/intelligence-models.md), [security disposition](../security/release-security-disposition.md).

## Additional workflows

The base demo proves Nutrition, Education and deterministic Q&A. Other domains require actual authorized inputs:

- Water: bounded supported Sentinel-2 catalogue/acquisition or existing validated local rasters; network access as required.
- Flood: authorized EOS-04 baseline/event calibrated inputs and matching geometry; Bhoonidhi access where acquiring. No source rasters bundled.
- Heat: compatible Landsat thermal/QA and Sentinel-2 vegetation inputs; cached acquisition dates remain visible.
- Atmosphere: compatible supported atmospheric products and quality metadata; keep source files local while redistribution terms are unresolved.
- Roads: attributed licensed Mapillary input manifest/photos or a local Mapillary token for supported acquisition. The empty setup directory does not create road observations.
- Sanitation/Education: authorized, privacy-reviewed facility/condition photos; no automatic defect claims.
- Development: authorized comparable observations and explicitly declared milestones.

Use [source manifests](../../datasets/manifests/) and existing domain integration guides. Do not treat historical acceptance job IDs as fresh-install inputs or run old acceptance scripts blindly against working data.
