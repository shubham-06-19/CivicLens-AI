# CivicLens AI

CivicLens AI is an open-source hackathon project with a submission deadline of December 22, 2026. This repository is in initialization: it contains structure and governance, but no production application code or build framework yet.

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

## Proposed runtime strategy

- Backend: Java 21 LTS via Gradle toolchains or a Java 21 container image.
- Processor: Python 3.12 inside its processing container.
- Frontend: Node.js 24 LTS inside its frontend container.
- Use ARM64-compatible container images and dependencies.
- Select Ollama or another local inference runtime only after feasibility experiments.

These are proposed project/container versions. Host software is not changed as part of initialization.

## Getting started

Setup instructions will be added when implementation choices are made. See [`.env.example`](.env.example) for placeholder configuration names; keep real values in local `.env` files, which are ignored by Git. Read [`AGENTS.md`](AGENTS.md) before contributing.

## Evidence and governance

Record commands and observed outcomes in `evidence/` using the task record template. Link task records from the evidence index. Record genuine model usage in the CSV ledger; do not invent model names or results.

## License

License selection is pending project owner approval. No license is implied by this repository scaffold.
