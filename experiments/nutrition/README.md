# Nutrition observation review

Nutrition records authorized, food-only photographs and versioned declared menus. A reviewer can record visible items, correct the record or defer. Menu comparison reports items not observed in the photograph. It cannot establish absence, consumption, food safety, calorie content or health. Uploaders must verify permission and the absence of people before submission. The service strips image metadata and bounds image dimensions and size. It cannot automatically establish consent or detect children. Do not upload identifying images.

The processor computes image quality heuristics, SHA-256 and pHash. The optional pinned DINOv2 CPU encoder provides normalized similarity features. The application abstains from food classification and returns no recognition confidence until a suitable labeled evaluation supports it. Similarity alerts require review and are not proof of reuse. Search covers the most recent 500 processed observations within the same institution. Reviews are append-only and preserve the original result.

## Isolated runtime

The processor Dockerfile uses the existing `civiclens-processor:006b` foundation image. Build it from `processor/Dockerfile` if it is absent. The Nutrition image adds CPU PyTorch and Transformers. Mount the existing Hugging Face cache containing `facebook/dinov2-small` revision `ed25f3a31f01632728cabb09d1542f84ab7b0056`. Model loading is offline. No weights are included in Git or the image.

```sh
NUTRITION_HF_CACHE=/absolute/path/to/hf-cache python3 experiments/nutrition/setup-local.py
docker compose --env-file experiments/nutrition/.env.local -f experiments/nutrition/compose.yaml up --build -d
```

Open `http://localhost:15973/nutrition`. The isolated API is on port 19080 and OIDC on 19180. The generated ignored environment file contains local test credentials. Use its analyst account for local sign-in. The project uses its own PostGIS and artifact volumes. Stop it with `docker compose --env-file experiments/nutrition/.env.local -f experiments/nutrition/compose.yaml down`. Add `-v` only when the isolated records should be deleted.

For the local end-to-end check, run `python3 experiments/nutrition/fetch-validation-images.py` to retrieve and verify the two attributed images listed in `source-manifest.json`, then run `python3 experiments/nutrition/verify-workflow.py`. The check provisions a reviewer role in the isolated development realm, tests access controls, submits real images, checks checksums and duplicates, and records a review. Attribution and CC BY-SA 4.0 terms accompany the examples. The workflow creates persistent records in the isolated database.

## Integration requirements

The shared Spring component scan discovers the controller, result mapper and persistence hook. Flyway reserves V130–V139 for Nutrition. Configure the same random `NUTRITION_SUBMISSION_KEY` in backend and processor. It binds authorized image references to the submitted job. Configure `NUTRITION_DINO_ENABLED=true`, the pinned offline model cache and CPU dependencies in the processor. Register `app.domains.nutrition.processor.register(registry, store)` in the shared bootstrap and route `/nutrition` to `NutritionDashboard` in the shared frontend. Add the Nutrition endpoints to the shared API contract during integration. Shared registries, navigation and root Compose were left unchanged.

The API registers institutions against authorized areas, grants reviewer access, submits raw JPEG or PNG bodies with bounded base64url JSON metadata, lists historical observations, retrieves authorized artifacts, returns similar observations and appends reviews. The submission header is `X-Nutrition-Metadata`, with an `Idempotency-Key`. Metadata includes institutionId, serviceDate, declaredMenu, foodOnlyConfirmed, authorizationBasis and attribution. Review requires a reviewer or admin role and access to the institution. Reviewers outside the institution owner need an explicit grant. Local development identity provisioning is unsuitable for production.

The two public food photographs are examples for workflow testing, not a labeled classification benchmark. Their attribution and licenses are recorded in the source manifest. Any distributed adaptations must satisfy the applicable CC BY-SA terms.
