# CivicLens AI

**Towards a Unified Source of Civic Truth for Government Authorities**

CivicLens brings satellite observations, field photographs and review records
into one evidence-backed local workspace. Government analysts can inspect
sources, compare observations, review candidates and ask questions grounded
in authorized findings. The project supports independent oversight and human
verification. It has no government endorsement or operational deployment claim.


## Start here

- [Four-minute demonstration](https://github.com/shubham-06-19/CivicLens-AI/releases/download/v1.0.0/CIVICLENS-DEMO-SYNCED.mp4)
- [Government presentation](https://github.com/shubham-06-19/CivicLens-AI/releases/download/v1.0.0/CIVICLENS-PRESENTATION.pdf)
- [Recommended final evidence PDF](https://github.com/shubham-06-19/CivicLens-AI/releases/download/v1.0.0/CivicLens-Final-Codex-Evidence-Pack.pdf)
- [Detailed sanitized evidence ZIP](https://github.com/shubham-06-19/CivicLens-AI/releases/download/v1.0.0/CivicLens-Final-Codex-Evidence-Pack.zip)
- [Download the evaluator package](https://github.com/shubham-06-19/CivicLens-AI/releases/download/v1.0.0/CivicLens-Evaluator.zip)

[Runnable release v1.0.0](https://github.com/shubham-06-19/CivicLens-AI/releases/tag/v1.0.0)

## Run locally

1. Install and start Docker Desktop.
2. Download and extract [CivicLens-Evaluator.zip](https://github.com/shubham-06-19/CivicLens-AI/releases/download/v1.0.0/CivicLens-Evaluator.zip).
3. Rename the included .env.example to .env.
4. Set DEV_ANALYST_PASSWORD to a unique password of at least 12 characters. The default username is analyst.
5. Open a terminal inside the extracted folder.
6. Run `docker compose up -d --wait`.
7. Open [http://localhost:5173](http://localhost:5173).
8. Sign in with the configured analyst account.

Docker Engine and Compose v2 are required. First startup needs internet access
to pull images. Ports 5173 and 8180 must be free. Custom images support
Linux ARM64 and AMD64. PostGIS runs on AMD64, so ARM64 hosts need AMD64
emulation. Services bind to loopback or remain private. This trusted local
profile is unsuitable for public hosting.

For the optional attributed-photo demonstration, run
`docker compose --profile demo run --rm demo` after startup. It needs network
access to Wikimedia Commons. The loader labels illustrative context and
scripted reviews, verifies image hashes and can resume. Stop with
`docker compose stop` to preserve data.

## Ten intelligence domains

| Domain | Capability and interpretation boundary |
| --- | --- |
| Water | Compare observed water extent with common valid coverage; exploratory and not lake-specific by default. |
| Flood | Inspect potential SAR change candidates and geometry diagnostics; independent accuracy is not validated. |
| Heat | Compare surface temperature and vegetation; surface temperature is not air temperature or individual exposure. |
| Atmosphere | Inspect satellite columns and aerosol observations; aerosol optical thickness is not surface PM or AQI. |
| Roads | Review attributed street images and annotations; automated defect detection is not validated. |
| Nutrition | Review meal photos, duplicates and declared menus; no validated food recognition or consumption estimate. |
| Sanitation | Review authorized images and visible-condition candidates with human confirmation. |
| Education | Review privacy-approved facility observations; no automated safety certification. |
| Development | Compare observations and declared milestones; spectral change alone does not prove construction progress. |
| AI Intelligence | Retrieve authorized evidence, cite findings and abstain when support is insufficient. |

The base release includes authenticated job execution, artifact integrity,
evidence and review persistence. Visual inference and local language models
are optional; they are not required for the default installation.

## Engineering and evidence

The feature-freeze acceptance recorded **281 passing application tests**
(81 backend, 123 processor, 77 frontend), 12 migrations, 33 authenticated
browser checks and 60 artifact integrity checks. These are historical
results, not a new test run. [Acceptance record](evidence/CL-D05-028.md)
and [Docker Hub acceptance](evidence/CL-D06-033B.md) document scope and limits.

- [Codex Evidence Pack source](submission/evidence-pack/README.md) and the
  [final PDF in the release](https://github.com/shubham-06-19/CivicLens-AI/releases/tag/v1.0.0)
- [Lifecycle timeline](submission/evidence-pack/LIFECYCLE-TIMELINE.md) and
  [model usage ledger](evidence/model-usage.csv)
- [Architecture](docs/architecture/architecture-freeze-005c.md) and
  [security limitations](docs/security/release-security-disposition.md)

The evidence maps **Understand, Plan, Build, Test, Review, Document, Ship
and Automate** to recorded work. Historical model and reasoning metadata
are reported only where available.

## Docker Hub images

[Backend](https://hub.docker.com/r/pikachu98/civiclens-backend) ·
[Processor](https://hub.docker.com/r/pikachu98/civiclens-processor) ·
[Frontend](https://hub.docker.com/r/pikachu98/civiclens-frontend) ·
[Bootstrap](https://hub.docker.com/r/pikachu98/civiclens-bootstrap) ·
[Demo](https://hub.docker.com/r/pikachu98/civiclens-demo)

[Published digests and build provenance](release/docker/image-manifest.json)
are pinned in the evaluator Compose file.

## Build from source

The [development installation guide](docs/release/INSTALLATION.md) describes
the source-build workflow with Java 25, Maven, Python 3.12 and Node 24 in
containers. See [release build definitions](release/docker/README.md) for
the image-only distribution and [repository architecture](docs/architecture/)
for service boundaries. Source builds require dependency downloads and are
optional for evaluators.

## Limitations and licensing

Coverage, observation dates and uncertainty accompany scientific findings.
Sparse observations limit trends. Visual suggestions and similarity do not
confirm defects or meals. AI answers require authorized evidence; deterministic
fallback remains available. No national-scale capacity, public hosting,
validated flood accuracy or official adoption is claimed.

Authored source is [Apache-2.0](LICENSE). Third-party components retain their
own terms. See [notices](THIRD-PARTY-NOTICES.md) and
[redistribution inventory](docs/release/REDISTRIBUTION-MANIFEST.md).
Raw restricted data, private photographs, credentials and model weights are
not bundled. The release includes owner-cleared presentation and video assets. See [media attribution and clearance](docs/release/FINAL-MEDIA-ATTRIBUTION.md).
