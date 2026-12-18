# Evaluator quickstart

On a trusted local machine with Docker/Compose v2+ and Python 3.9+, run from the extracted source directory:

```sh
./scripts/release/setup.sh
./scripts/release/start.sh
./scripts/release/load-demo.sh --download-inputs
./scripts/release/verify.sh
```

Initial image builds and three approved image downloads require internet access. The base demo needs no GPU, model weights or private provider accounts. ARM64 hosts require Docker AMD64 emulation for PostGIS.

Open http://localhost:5173. In a private local editor, read `.env` for `DEV_ANALYST_USERNAME` / `DEV_ANALYST_PASSWORD`. After loading, the separate reviewer login is in `outputs/demo/state.reviewer.env` (mode 0600). Do not share these files. Keycloak is at http://localhost:8180; ordinary users do not need its admin console.

Follow [the guided demonstration](DEMO-GUIDE.md): School meals → duplicate and deferred-menu review → School facilities → privacy and uncertain inspection → Ask CivicLens → citations → report. The three food submissions use two photographs; the duplicate is intentional. Scripted reviews and illustrative location/menu/date context are clearly labeled.

Rerun the loader with the same state for safe resumption. Verification adds one diagnostic job and area per invocation, clearly marked as nonscientific; it does not acquire satellite data. Stop safely:

```sh
./scripts/release/stop.sh
```

Containers, identity state and persistent data are retained. See [installation](INSTALLATION.md), [troubleshooting](TROUBLESHOOTING.md), [source licenses](DEMO-DATA.md) and [optional Qwen](INSTALLATION.md#optional-local-qwen). CL-D06-029B will independently test a clean installation; the packaging checks used the existing isolated stack.
