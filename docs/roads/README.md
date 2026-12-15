# Road Intelligence

Roads discovers Mapillary imagery within an authorized polygon and date range, checks image integrity and basic exposure/sharpness, and presents observations for review. A camera point marks the image position. Defect locations are not inferred from camera coordinates. Reviewers can draw normalized image boxes for potholes, cracking and surface deterioration, record optional reviewer confidence, and mark a view uncertain, without visible defects, or without a visible road scene. Reviews use a version check and are audited.

## Data and interpretation

Mapillary images are shared under [CC BY-SA 4.0](https://help.mapillary.com/hc/en-us/articles/115001770409-CC-BY-SA-license-for-open-data). Preserve the source image link, contributor attribution, profile link where supplied, license link, and applicable ShareAlike terms for adaptations. Raw images and generated artifacts stay outside Git. Review privacy and redistribution obligations before exporting images or derived material.

Quality checks measure exposure and edge variation. They cannot establish whether a road is visible. SHA-256 detects identical bytes. A 64-bit pHash distance of 10 or less suggests manual duplicate review and can miss crops. Historical pairs require at least 30 days, at most 25 m separation and at most 15° heading difference. These are screening heuristics. Reviewers must confirm the same road surface and viewpoint before comparing conditions. Missing direction leaves comparison unavailable. No road network is associated with the camera points.

No validated road defect detector is available in this repository. Automated detection and confidence are unavailable. Human annotations remain candidates, and the system does not estimate physical dimensions or engineering severity. DINOv2 embeddings support image similarity only. A bounded review found a [RoadEYE model card](https://huggingface.co/AkumaDachi/RoadEYE_RFDETR_Medium) declaring Apache-2.0, but its weights, runtime, training provenance and performance on the local sample were not verified. It is not used.

## Runtime and integration

- Register `app.domains.roads.processor.register(registry)` in `processor/app/main.py`. The plugin uses the existing artifact store and runs the bounded acquisition and analysis in a worker thread.
- Set `MAPILLARY_ACCESS_TOKEN` on the processor only for live search. An empty token returns `ROADS_PROVIDER_NOT_CONFIGURED`. The live request uses the Mapillary Graph API and downloads at most 25 thumbnails, each capped at 8 MiB. Signed thumbnail URLs and tokens are never persisted. No pagination or unrestricted retries are used.
- For cache mode, set `ROADS_INPUT_ROOT` to a read-only operator-provided directory containing `acquisition-manifest.json` and `images/<image_id>.jpg`. The manifest must identify Mapillary, coordinates, UTC capture times, attribution and SHA-256. Paths from the manifest are ignored. Provision only licensed data. The default directory is `/var/lib/civiclens/roads-cache`.
- Include the backend `ai.civiclens.domains.roads` components and Flyway migration V140. The mapper publishes camera findings with source and image evidence. The persistence hook saves the summary. The review table owns reviewer decisions. No migration outside V140–V149 is allocated.
- Add `roads` to the trusted AOI replacement list in `ProcessorExecutionCoordinator`, and publish the Roads request, review and response schemas in the shared API contract. The domain controller submits trusted geometry from the authorized AOI.
- Register `RoadsDashboard` in `frontend/src/main.tsx` for `/roads`, replacing the Roads placeholder. Existing navigation already includes Roads. The map uses attributed OpenStreetMap raster tiles, which require network access and compliance with the tile service usage policy. Configure an approved tile service for deployments that require one.
- The existing processor dependencies include Pillow, ImageHash and Shapely. DINOv2 is used only by the offline benchmark. Production detection requires a separately validated, licensed model and an evaluation set.

The API provides `GET /api/v1/roads/areas`, `GET /api/v1/roads/analyses?areaId=…`, `POST /api/v1/roads/analyses`, `GET /api/v1/roads/analyses/{jobId}` and `PUT /api/v1/roads/observations/{findingId}/review`. Submission requires analyst or administrator access and an idempotency key. Review requires reviewer or administrator access and the current review version. Both enforce AOI ownership or administrator access.

## Local checks

Run the processor tests with the project processor dependencies and pytest installed.

```sh
PYTHONPATH=processor python -m pytest processor/tests/unit/roads -q
JAVA_HOME=/path/to/jdk-25 mvn -f backend/pom.xml -Dtest=RoadsAnalysisControllerTest,RoadsProcessorResultMapperTest,RoadsAuthorizationTest test
npm --prefix frontend run typecheck
npm --prefix frontend test -- --run tests/roads-types.test.ts
```

With a licensed local cache, `experiments/roads/run_processor.py --cache <cache>` exercises the real shared artifact store and verifies every written reference. `experiments/roads/benchmark.py --cache <cache> --embeddings` uses the pinned cached DINOv2 weights through the existing vision adapter. The benchmark requires the vision environment, Shapely and `HF_HOME` pointing to the existing cache. It enforces offline loading. Both scripts write only under ignored `experiments/roads/output/` by default.
