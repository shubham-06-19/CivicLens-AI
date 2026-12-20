# CivicLens AI 1.0.0 — Docker Hub release

## Evaluator quickstart

1. Download and extract `CivicLens-Evaluator.zip` from the release. It contains
   `compose.yaml` and `.env.example`. For separate downloads, GitHub names
   the template `default.env.example`.
2. Rename `.env.example` (or `default.env.example`) to `.env`.
3. Set a unique `DEV_ANALYST_PASSWORD` of at least 12 characters. The default
   username is `analyst`. Keep the file private.
4. Run `docker compose up -d --wait`.
5. Open [http://localhost:5173](http://localhost:5173) and sign in.

Docker Engine and Compose v2 are required. No source checkout, language
runtime, build or host-side setup script is needed. Internet access is
required for initial image pulls. Ports 5173 and 8180 must be free. The custom
images support Linux AMD64 and ARM64. PostGIS uses AMD64, so ARM64 hosts need
AMD64 emulation. The frontend and Keycloak bind to loopback. The backend,
processor and database remain private. This is a trusted local evaluation
profile, not a public hosting configuration.

Compose initializes internal credentials once in persistent volumes, runs
migrations and configures Keycloak automatically. The default workspace is
empty. Visual inference and provider credentials are optional and disabled
by default.

## Optional demonstration

After the core stack is healthy, run

```sh
docker compose --profile demo run --rm demo
```

The resumable loader needs internet access to Wikimedia Commons for three
approved photographs. It verifies pinned hashes and records attribution.
Reviews, menus and locations are illustrative. No satellite imagery or
models are downloaded. Repeating the command reuses the named demo state.
Open School meals, School facilities and Ask CivicLens to inspect the results.
A failed download stops the loader rather than substituting an image.

## Stop, resume and reset a password

```sh
docker compose stop
docker compose up -d --wait
```

These commands preserve data. Do not remove volumes to reset a password.
To reset the analyst password, edit `.env` while keeping the same username,
then run with the stack up

```sh
docker compose run --rm --no-deps initialize
docker compose run --rm --no-deps oidc-bootstrap reset-analyst-password
```

Normal startup preserves existing account passwords. Back up the database,
Keycloak, credential, artifact and demo volumes together.

## Release provenance

The custom image references are pinned to Docker Hub multi-platform index
digests. [Image manifest](image-manifest.json) records platform digests and
local build provenance. The release includes Linux AMD64 and ARM64 images;
upstream PostGIS remains AMD64-only. Third-party terms and attribution apply
to optional demonstration material.
