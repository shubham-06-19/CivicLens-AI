# CivicLens AI 1.0.0 — local Docker release candidate

**Publication pending.** The default `civiclens-local` namespace is a local
build tag. Do not distribute this Compose file as a published release yet.
The owner must approve licensing and disclosure review, choose the Docker Hub
namespace and authorize publication. No images have been pushed.

## Evaluator experience after publication

The release maintainer must first replace the default namespace in
`compose.yaml` with the authorized Docker Hub namespace and pin the published
image digests. The four core custom images and optional demo image must exist
there. Once published, download only `compose.yaml` and `.env.example`.

Rename `.env.example` to `.env` and set a unique `DEV_ANALYST_PASSWORD` of
at least 12 characters. Keep the default username or choose a distinct
3–64 character username using letters, numbers, dots, underscores or hyphens.
For literal dollar signs or spaces, use single quotes in the Compose
environment file. Keep this file private.

```sh
docker compose up -d --wait
```

Open http://localhost:5173 and sign in with the configured analyst account.
Docker Engine with Compose v2+ is required. No source checkout, language
runtime, build or host setup script is required. Internet access is needed
to pull images on first use. Port 5173 and 8180 must be free. PostGIS uses
`linux/amd64`; ARM64 hosts need AMD64 emulation. Custom images were built locally for ARM64 and AMD64. The
Docker Hub multi-platform index remains to be published and verified.
Fresh local diagnostic acceptance passed on both architectures, using emulation
for AMD64 on the ARM64 host.

The frontend and Keycloak bind to loopback. Backend, processor and database
are private. The default profile does not include visual inference or
provider credentials. It starts an empty local workspace. This is a trusted
local evaluation profile, not a public hosting configuration.

## Optional demonstration

```sh
docker compose --profile demo run --rm demo
```

Run this after the core stack is healthy. It waits for the existing resumable loader, using three approved public
photographs. It needs internet access to Wikimedia Commons. The loader checks
the pinned hashes, records attribution and keeps state in a named volume.
Reviews, menu and locations are explicitly illustrative. No satellite data
or models are downloaded. Repeating the profile reuses the same state.
Open School meals, School facilities and Ask CivicLens to inspect the results.
A failed download stops the demo rather than substituting an image.

Alternatively, `docker compose --profile demo up -d --wait` starts the loader
in the background. The wait can finish before loading completes. Check
`docker compose --profile demo ps -a demo` for its exit status.

## Password reset

Edit `.env` with the new analyst password, keeping the same username. With the
stack running, explicitly initialize the new local configuration and reset
the account:

```sh
docker compose run --rm --no-deps initialize
docker compose run --rm --no-deps oidc-bootstrap reset-analyst-password
```

Normal startup preserves existing user passwords. Changing the file alone
does not reset an existing account. The generated internal credentials remain
in named volumes. Do not remove or recreate credential, Keycloak, database,
artifact or demo volumes to fix a password. Back up these volumes together.
Changing the analyst username on an existing installation is rejected to
protect ownership. Docker administrators can inspect container environments
and volumes; restrict Docker access to trusted operators.

## Stop and resume

```sh
docker compose stop
docker compose up -d --wait
```

These commands preserve named volumes. Avoid `docker compose down -v` unless
you deliberately intend to erase this installation and have a backup.

## Local release engineering

The image-only Compose file contains no build directives. Initialization
generates internal secrets once in `credential-state`. Separate role volumes
contain only the credentials needed by each service. The bootstrap volume is
root-readable and contains the configured analyst password for initial
creation or explicit reset. Keycloak data persists separately. The existing
OIDC bootstrap reconciles client configuration and creates missing users.
Viewer credentials are generated, and the demo loader creates a separately
scoped reviewer.

From the repository root, maintainers can build local tags with

```sh
docker build -f release/docker/Dockerfile.backend -t civiclens-local/civiclens-backend:1.0.0 .
docker build -f release/docker/Dockerfile.frontend -t civiclens-local/civiclens-frontend:1.0.0 .
docker build -f release/docker/Dockerfile.bootstrap -t civiclens-local/civiclens-bootstrap:1.0.0 .
docker build --target release -f "$PWD/release/docker/Dockerfile.processor" -t civiclens-local/civiclens-processor:1.0.0 processor
docker build -f release/docker/Dockerfile.demo -t civiclens-local/civiclens-demo:1.0.0 .
```

Dockerfile-specific ignore rules restrict build contexts. No local environment
files, source imagery, model caches or volumes are copied. The build uses
network access for normal dependencies. The manifest records local image
configuration digests and sizes. Registry manifest digests are pending.

Before publishing, obtain the owner's namespace and explicit authorization,
then authenticate locally with Docker Hub without sharing a token in chat.
Review project licensing, third-party notices and historical credential/privacy
exposure. The approved upstream PostGIS image includes a Debian default
Snakeoil TLS key; the local database does not use it for TLS. See the layer
scan scope and finding in the task evidence. Build and test each target architecture, publish only authorized
images, record registry index and platform digests, replace the local namespace
in Compose, and repeat the fresh installation with actual registry pulls.
See `evidence/CL-D06-029C.md` for the local acceptance scope.
