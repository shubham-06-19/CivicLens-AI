# CivicLens AI

CivicLens AI is an open-source hackathon project with a submission deadline of December 22, 2026. The repository contains an integrated application foundation and validated feasibility PoCs. Domain algorithms and production domain acceptance remain outstanding.

## Repository hierarchy and responsibilities

```text
backend/                  Java API and service modules, grouped by shared concern and civic domain
  application/            Application orchestration
  common/                 Shared backend types and utilities
  acquisition/            Data source adapters
  evidence/               Evidence metadata and provenance
  geospatial/             Spatial services and operations
  jobs/                   Background job boundaries
  security/               Authentication and authorization boundaries
  reporting/              Report assembly and delivery
  domains/                Domain-specific backend modules (roads, flood, water, heat, nutrition,
                          sanitation, education, development, intelligence)
processor/                Python data and AI processing service
  app/core/               Processor configuration and shared core
  app/acquisition/        Satellite and street imagery acquisition adapters
  app/geospatial/         Geospatial processing
  app/vision/             Computer vision workflows
  app/inference/          Model runtime integration boundary
  app/preprocessing/      Input normalization and preparation
  app/domains/            Domain processing (roads, flood, water, heat, nutrition, sanitation,
                          education, development)
  tests/                  Processor unit, integration, and regression test locations
frontend/                 Web client
  public/                 Static assets
  src/components/         Shared UI components
  src/layouts/            Page layouts
  src/pages/              Top-level pages
  src/features/           Civic domain and overview features
  src/maps/               Mapping components and utilities
  src/hooks/              Shared frontend hooks
  src/services/           API and service clients
  src/types/              Shared TypeScript types
  src/utils/              Frontend utilities
  src/styles/             Global and shared styles
  tests/                  Frontend tests
database/                 Database assets: migrations and seeds
infrastructure/           Runtime/deployment assets: Docker, monitoring, deployment
datasets/                 Local datasets are ignored; manifests and approved fixtures are trackable
  manifests/               Dataset source, license, and provenance manifests
  fixtures/                Small approved test fixtures
models/                    Model weights are ignored; manifests remain trackable
  manifests/               Model metadata, licensing, and retrieval notes
experiments/               Feasibility experiments for satellite, street imagery, vision, and LLMs
benchmarks/                Satellite, computer vision, LLM, and performance benchmarks
scripts/                   Setup, data, testing, and deployment scripts
tests/                     Cross-component integration, end-to-end, security, and performance tests
docs/                      Requirements, architecture, ADRs, API, feasibility, algorithms, planning,
                           security, reviews, deployment, and user guide
evidence/                  Discovery through deployment task records and supporting evidence
.github/                   GitHub workflows and issue templates
```

Empty leaf directories contain `.gitkeep` placeholders until real project artifacts are added.

## Runtime baseline

- Backend: Java 25 and Maven.
- Processor: Python 3.12.9 in its container.
- Frontend: Node.js 24 in its container.
- PostgreSQL 17 with PostGIS 3.5. The local PostGIS container uses `linux/amd64` emulation on ARM64; other supported containers run natively.
- Processing and visual inference are CPU-only; paid APIs and GPUs are not required.

These are integration task runtime targets. See the deployment architecture and task evidence for executed checks.

## Getting started

For a local stack, run `scripts/setup/bootstrap-local.sh`, then `docker compose up --build -d`. Run `docker compose --profile test run --build --rm backend-integration-tests` for real PostGIS tests and `python3 scripts/testing/e2e-diagnostic.py` for the end-to-end path. The local Keycloak realm uses browser authorization-code/PKCE; the CLI harness uses a separate local-only test client. Stop with `docker compose down`; retain or remove persistent volumes explicitly with Docker Compose options. Operational notes are in [`docs/architecture/deployment-and-data-flow.md`](docs/architecture/deployment-and-data-flow.md). `.env` is ignored; bootstrap preserves existing provider credentials and appends generated local secrets only when missing. Read [`AGENTS.md`](AGENTS.md) before contributing.

Local browser sign-in returns through `/auth/callback` on `http://localhost:5173` or `http://127.0.0.1:5173`. Keycloak bootstrap reconciles the existing frontend client as well as the imported realm. To use a different origin, set `FRONTEND_PUBLIC_ORIGINS` to a comma-separated list of explicit origins (HTTPS outside loopback), configure the frontend's OIDC issuer as appropriate, and rerun `docker compose up --force-recreate keycloak-bootstrap`. Do not use wildcard origins. After startup, `python3 scripts/testing/e2e-batch1.py` runs real domain jobs; it can reuse completed jobs with `--reuse-job DOMAIN:JOB:AREA`.

The local release uses supervised review with visual inference disabled.
[Optional model setup](docs/deployment/intelligence-models.md) separates Qwen
from the experimental visual profile. Bootstrap creates the empty Roads
directory. Cached analysis requires authorized inputs under
`experiments/vision/output/roads`. These directories contain local
assets and must remain outside Git. Bootstrap generates the local Nutrition
submission-signing key without replacing existing secrets. The optional
`MAPILLARY_ACCESS_TOKEN` enables live Roads catalogue access; cached workflows
do not require it. Run `python3 scripts/testing/e2e-batch2.py` against the
running stack to exercise attributed food and road samples, review, artifact
integrity and grounded queries. The harness creates local records and
temporarily grants the local analyst reviewer access, revoking it afterward.
Use the documented local setup only in a trusted development environment.

## Evidence and governance

Record commands and observed outcomes in `evidence/` using the task record template. Link task records from the evidence index. Record genuine model usage in the CSV ledger; do not invent model names or results.

## License

License selection is pending project owner approval. No license is implied by this repository scaffold.
