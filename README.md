# CivicLens AI

CivicLens AI is an open-source hackathon project. The submission deadline is December 22, 2026.

## Project status

Project initialization only. Application functionality has not been implemented.

## Repository layout

- `backend/` — API and service code
- `processor/` — document and data processing
- `frontend/` — user interface
- `infrastructure/` — deployment and infrastructure configuration
- `database/` — schema and database migrations
- `datasets/` — dataset documentation and approved small fixtures; local datasets are not committed
- `models/` — model documentation and configuration; model weights are not committed
- `benchmarks/` — benchmark definitions and results
- `scripts/` — development and maintenance scripts
- `docs/` — architecture and project documentation
- `evidence/` — task records and reproducible evidence index

## Getting started

Prerequisites and setup instructions will be documented here as implementation decisions are made. See [`.env.example`](.env.example) for the names of configuration values; copy it to `.env` and supply values locally when needed. Never commit secrets.

## Proposed runtime strategy

- Run the backend on Java 21 LTS, selected through Gradle toolchains or a Java 21 container image.
- Run Python processing with Python 3.12 inside its container.
- Run the frontend with Node.js 24 LTS inside its container.
- Select ARM64-compatible container images and dependencies for development and deployment.
- Evaluate Ollama and alternative local inference runtimes in feasibility experiments before choosing a runtime or downloading model weights.

These are proposed project runtimes; the current host versions are recorded in the task evidence and will not be changed as part of initialization.

## Development

Read [`AGENTS.md`](AGENTS.md) before making changes. Record validation evidence and model usage as described in [`evidence/evidence-index.md`](evidence/evidence-index.md).

## License

License selection is pending. Do not assume a license until the project maintainers choose one.
