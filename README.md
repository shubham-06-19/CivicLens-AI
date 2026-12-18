# CivicLens AI

**Civic evidence people can inspect, question and act on.**

Civic decisions often depend on scattered satellite observations, photographs and reports. CivicLens brings those sources into one map-first workspace, with traceable findings, explicit uncertainty and authorized human review. Citizens can understand local observations; municipal officers can compare evidence; school administrators can review meals and facilities; analysts can ask grounded questions across domains.

Built for the 22 December 2026 hackathon. Ten domains are integrated in an authenticated **local evaluation application**. This is not an operational public-warning service or a deployed municipal system. Project licensing is awaiting owner approval.

[Quickstart](docs/release/QUICKSTART.md) · [Demo guide](docs/release/DEMO-GUIDE.md) · [Evidence](evidence/evidence-index.md) · [Limitations](docs/security/release-security-disposition.md)

## A civic workspace, not a model console

Select an area, choose observations, run a background analysis, inspect the results and their sources, then download an authorized report. Photographic workflows preserve human review; Ask CivicLens cites stored evidence and abstains when it cannot support a conclusion.

![CivicLens desktop Explore workspace](docs/ux/screenshots/explore-desktop.png)

*Actual desktop interface in an empty state. No observations or metrics are fabricated; the coordinate canvas explicitly indicates that no basemap is configured.*

<img src="docs/ux/screenshots/heat-mobile.png" width="320" alt="CivicLens mobile Heat workflow with exploratory-only label and no selected area">

*Actual mobile Heat interface. Its cached-data description is a workflow prerequisite, not a promise that satellite data ships with the release. Both retained screenshots were inspected for disclosure; neither contains credentials, personal records or licensed source imagery.*

## Ten intelligence domains

| Domain | What users can do | Interpretation boundary |
| --- | --- | --- |
| Water | Compare observed water extent with valid-coverage accounting | Exploratory segmentation; not automatically lake-specific |
| Flood | Inspect SAR change candidates and geometry/coverage diagnostics | Potential inundation, not confirmed flood extent or forecasting |
| Heat | Compare surface temperature and vegetation context | Surface temperature is not air temperature or health risk |
| Atmosphere | Inspect satellite atmospheric columns and aerosol observations | Aerosol optical thickness is not surface PM or AQI; sparse support limits trends |
| Roads | Review attributed street photographs, annotations and evidence | Automatic pothole/defect classification is not validated |
| Nutrition | Inspect meal photos, exact duplicates, declared-menu context and reviews | No validated food recognition, nutrition estimate or proof of consumption |
| Sanitation | Review authorized images and visible-condition candidates | No validated automatic waste detection |
| Education | Review privacy-approved facility photographs and inspections | No automated structural safety or compliance certification |
| Development | Review historical observations and declared milestones | Spectral change is not proof of construction progress |
| AI Intelligence | Ask questions grounded in authorized findings, with citations and reports | Abstention and deterministic numerical claims remain authoritative |

## Run the real-photograph demonstration

Prerequisites: Docker with Compose v2+, Python 3.9+ and a trusted local machine. Initial builds need internet access. ARM64 requires AMD64 emulation for PostGIS; other supported services run natively. No paid API, provider credential, GPU or model weights are required for the base demonstration.

```sh
./scripts/release/setup.sh
./scripts/release/start.sh
./scripts/release/load-demo.sh --download-inputs
./scripts/release/verify.sh
```

Open [CivicLens on localhost](http://localhost:5173). Read `DEV_ANALYST_USERNAME` and `DEV_ANALYST_PASSWORD` privately from the generated `.env`; never upload that file. The loader creates a separate scoped reviewer, whose login is in ignored `outputs/demo/state.reviewer.env`. Keep these local credentials private.

1. Sign in as the analyst and open **School meals**. Inspect the demonstration institution, two real public food photographs and the intentional third duplicate.
2. Review the declared menu and explicitly deferred menu comparison. The menu and service date are illustrative, not observed meal-service facts.
3. Open **School facilities**. Inspect the licensed empty classroom, independent privacy approval and uncertain inspection with no invented defects.
4. Open **Ask CivicLens**. Inspect the saved “Summarize nutrition and education” answer, follow its two citations and download the authorized report. “Predict flood risk” demonstrates abstention.
5. Rerun the loader with the same state to verify that records and reviews are reused.

Reviews are labeled **SCRIPTED DEMONSTRATION REVIEW**. A distinct reviewer account exercises the authorization and persistence workflow; this is not a new independent human assessment. The registered location is illustrative, not verified photograph geolocation. [Inputs and licenses](docs/release/DEMO-DATA.md).

```sh
./scripts/release/stop.sh
```

Shutdown stops containers without deleting identity state, database records or artifacts. See [installation](docs/release/INSTALLATION.md) for custom ports and [troubleshooting](docs/release/TROUBLESHOOTING.md) for recovery. Independent clean-install acceptance is the next CL-D06-029B gate; bounded checks against an existing isolated installation do not replace it.

## Architecture

```mermaid
flowchart LR
  User[Browser: React / TypeScript / MapLibre] -->|OIDC + PKCE| Identity[Local Keycloak]
  User -->|Same-origin authorized API| Java[Java 25 / Spring Boot]
  Java -->|Jobs, findings, evidence, audit| DB[(PostgreSQL 17 / PostGIS 3.5)]
  Java -->|Private authenticated execution| Python[Python 3.12 processors]
  Java --> Store[(Private artifacts)]
  Python --> Store
  Java -. Optional grounded claim ordering .-> Qwen[Private CPU Qwen runtime]
```

Spring Boot owns authorization, durable jobs and transactional result persistence. Python owns computation. PostgreSQL/PostGIS and Flyway provide spatial storage and migrations. React/TypeScript and MapLibre provide the interface; Maven and Node 24 build the application. Docker Compose runs services locally. GitHub Actions provides repository verification. Database and processor endpoints are not published to the host.

## Base deployment and optional inference

The base release supports quality checks, hashing, supervised reviews and deterministic evidence-grounded answers. Torch/Transformers, DINOv2 similarity and OWL visual suggestions are excluded from the default serving image. The experimental visual overlay remains security-restricted and is **not an evaluator prerequisite**.

Optional **Qwen2.5-1.5B-Instruct Q4_K_M** runs through the validated CPU llama-cpp bridge, behind an authenticated private API. It orders approved claims; it does not supply unchecked numerical facts. Unavailable or invalid inference falls back to deterministic answers. Follow [Qwen-only setup](docs/release/INSTALLATION.md#optional-local-qwen); do not run the all-model downloader for the base release.

## Verified engineering evidence

These are recorded outcomes, not newly repeated or additive benchmark runs:

- **Ten integrated domains**, **12 database migrations** and **281 final application regression tests**: 81 backend, 123 processor and 77 frontend; zero failures and zero skips. [Final acceptance](evidence/CL-D05-028.md).
- **33 authenticated route/viewport checks** and **60 original artifact integrity checks** in that acceptance. They are not additional unit tests.
- **12 additional focused demo-loader tests**, **four fresh reproducible processing jobs**, and **14 demonstration artifact retrieval paths** verified with checksum, size and cross-user denial checks. Repeat runs retained identical counts. [Demo evidence](evidence/CL-D06-029A.md).
- **2.75 GiB combined peak sampled memory** in the documented local benchmark with private Qwen and no visual overlay. This is a maximum among ten samples, not a continuous peak, minimum system requirement or capacity guarantee. [Benchmark configuration](docs/testing/performance-benchmark.md).

## Limits, security and privacy

Satellite analyses retain source dates, spatial support, valid coverage and uncertainty. Flood independent accuracy validation is NOT_EXECUTED; exploratory products are not operational warnings. Heat does not estimate individual exposure. Small atmospheric comparisons must not support reliable trend claims. Image similarity and uncalibrated suggestions do not establish class identity or defects.

Use this release on a trusted host with loopback-only ports. OIDC/PKCE, roles, owner-scoped evidence, private artifacts and independent Education privacy approval remain enforced. No public hosting, TLS ingress or comprehensive outbound network-policy assurance is supplied. Do not upload personal or unauthorized images. Protect `.env`, model caches, downloads and local state. Rotate credentials previously exposed outside the repository before publication. [Security disposition](docs/security/release-security-disposition.md) and [publication review](docs/release/PUBLICATION-REVIEW.md).

## Development with Codex

Requirements, architecture decisions, commands, observed failures and test outcomes are recorded in [task evidence](evidence/evidence-index.md). The [model-usage ledger](evidence/model-usage.csv) separates observed metadata from unavailable model details. [AGENTS.md](AGENTS.md) defines evidence and security rules. Architecture and domain handoffs supported independent work streams; acceptance records, not generated plans, determine validated capability.

## Repository map

```text
backend/src/       Spring Boot services; Flyway migrations under main/resources/db/migration
processor/         Scientific and visual processing, tests and runtime image
frontend/          React/TypeScript UI, API clients and tests
infrastructure/    Identity bootstrap and deployment components
scripts/release/   Setup, startup, real-photo loader, verification, shutdown and source archive
experiments/       Feasibility code and source manifests; local outputs are excluded
datasets/manifests/ Source provenance and data restrictions
models/manifests/  Model provenance; no weights bundled
docs/              Requirements, architecture, algorithms, security, UX and evaluator guides
evidence/          Dated execution records and development-model ledger
```

## Licensing and attribution

**No project LICENSE has been selected. Owner approval is required before public redistribution terms can be stated.** Availability of this source package does not imply an MIT, Apache or other code license. Third-party datasets and dependencies retain their own terms; see [third-party notices](docs/release/THIRD-PARTY-NOTICES.md).

The demo uses CC0 classroom and CC BY-SA 4.0 meal photographs with source, author and checksum attribution. Images are downloaded from their recorded sources, not bundled. Restricted satellite products, private uploads, provider tokens and model weights stay outside Git and the source archive. No repository publication has been performed.
