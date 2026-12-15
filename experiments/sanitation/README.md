# Sanitation observation review

Sanitation supports authorized location-tagged uploads and bounded Mapillary AOI searches. Search requires an operator-provided Mapillary access token. Public thumbnails retain source attribution and CC BY-SA 4.0 terms. Reviewers draw normalized boxes for visible waste accumulation or overflowing bins and assign a priority and optional reviewer confidence. Original observations and append-only review versions remain available. Findings are the latest reviewed candidates. A camera position does not establish the position of waste.

The CPU DINOv2 encoder supplies similarity features only. SHA-256 and pHash provide duplicate review signals, with cosine and pHash thresholds used for triage. No automatic waste detector is validated. Image quality checks use exposure and edge variation heuristics. Historical comparisons screen for a 25 m location separation and 30 day interval, then require human viewpoint and visibility review. These thresholds are exploratory. No physical change, waste quantity, disease risk or chemical hazard is inferred.

## Isolated verification

Build the existing foundation image `civiclens-processor:006b` if it is unavailable. Point to the existing Hugging Face cache containing the pinned model revision. The processor loads weights offline.

```sh
SANITATION_HF_CACHE=/absolute/path/to/hf-cache python3 experiments/sanitation/setup-local.py
docker compose --env-file experiments/sanitation/.env.local -f experiments/sanitation/compose.yaml up --build -d
```

Open http://localhost:16073/sanitation. The isolated API uses port 19280 and OIDC uses 19380. Local credentials are generated in the ignored environment file. To enable live search, supply `MAPILLARY_ACCESS_TOKEN` securely in the environment when starting Compose. Do not put tokens in tracked files. The stack has separate database and artifact volumes.

To run the real-image workflow, point `SANITATION_VALIDATION_SOURCE` to the existing Mapillary acquisition directory containing `images/<id>.jpg`. The two required images and checksums are listed in [source-manifest.json](source-manifest.json). The script creates isolated records, verifies idempotency, duplicate alerts, artifact integrity, access control, review persistence and comparison screening. It uses licensed examples without asserting that waste is present.

```sh
SANITATION_VALIDATION_SOURCE=/absolute/path/to/roads-output python3 experiments/sanitation/verify-workflow.py
docker compose --env-file experiments/sanitation/.env.local -f experiments/sanitation/compose.yaml down
```

Do not add `-v` unless the isolated records should be deleted. Images, model caches, local environment files and generated artifacts remain outside Git.

## Central integration

The integration owner must register `app.domains.sanitation.processor.register(registry, store)` in the shared processor bootstrap and route `/sanitation` to `SanitationDashboard` in the shared frontend. Publish the domain endpoints in the global OpenAPI contract. Provision the same random `SANITATION_SUBMISSION_KEY` to backend and processor, enable `SANITATION_DINO_ENABLED`, mount the pinned offline cache, and configure the Mapillary token on the private processor only. Flyway V160 is allocated to Sanitation within V160–V169. Spring discovers the domain controller and result adapters through component scanning.

The upload endpoint requires an authorization and non-identifying-content attestation. It strips image metadata and limits image size. The application cannot independently verify consent or detect people. Public imagery relies on provider privacy handling. Production retention, deletion, access review and attribution compliance require policy approval. Live Mapillary access needs a configured token and has not been verified in the isolated workflow.

See [the execution record](../../evidence/CL-D03-016.md) and [task model ledger](../../evidence/CL-D03-016-model-usage.csv).
