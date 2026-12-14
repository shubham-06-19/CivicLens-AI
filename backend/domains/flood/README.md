# Flood Intelligence vertical slice

**Implementation status: EXPLORATORY_ONLY.** This module compares the locally acquired EOS-04 MRS Level-2B May 22, 2024 baseline with the June 25, 2024 event observation over the exact WGS84 bbox `[94.85, 27.35, 94.98, 27.50]`. It does not report a confirmed flood extent, forecast, causal finding, or population exposure estimate.

## Implemented ownership

- `backend/src/main/java/ai/civiclens/flood/FloodController.java` is the Flood-owned submission and status API. It permits analyst/admin submission, enforces AOI ownership and the acquired AOI envelope, pins the geometry-assessed scene pair, records provenance and audit metadata, and delegates durable execution to the core job service.
- `backend/src/main/resources/db/migration/V110__flood_analysis_selection.sql` uses the reserved Flood migration band and links immutable scene selection and exploratory parameters to the core job and source-observation records.
- `processor/app/domains/flood/` registers `flood/analysis` in the private processor through the Flood runtime entry point, validates allowed scenes and exploratory controls, invokes the existing `experiments/satellite/flood_detection.py` implementation, and writes generated outputs into the shared artifact store with SHA-256 references. The existing algorithm remains the single scientific implementation.
- `frontend/src/features/flood/` contains the isolated Flood dashboard entrypoint, MapLibre view, AOI drawing, date pair, incidence/filter/threshold controls, async job polling, artifact-backed GeoJSON overlay and layer controls.
- `backend/domains/flood/docker-compose.override.yml` assigns a Compose project with separate local ports: frontend 5273, Keycloak 8280, backend 8288, database 55432. The processor is private; project-named volumes and networks do not collide with the default stack. Root environment secrets are interpolated and are not copied into tracked files.

## API and run behavior

`POST /api/v1/flood/runs` accepts an OIDC-authenticated analyst request with `Idempotency-Key`, `areaId`, the baseline/event scene identifiers, `incidenceToleranceDeg` (1, 2, or 3), `speckleFilter` (`none` or `median3-db`), `waterThresholdOffsetDb` (-1, 0, or 1), `changePercentile` (90, 95, or 99), and optional `acquireBaseline`. Only the selected May 22/June 25 pair and exact acquired bounding envelope are accepted because other dates/geometries are not covered by these local pixels. The response is asynchronous and returns a job ID/status URL. `GET /api/v1/flood/runs/{jobId}` is scoped to the AOI owner/admin and returns selection, job state, persisted finding payload, authorized artifact identifiers, and limitations. Artifacts are retrieved through the core authorized `/api/v1/artifacts/{id}/content` endpoint.

The optional baseline refresh delegates to the existing Bhoonidhi authentication and ZIP range-member extraction/calibration/alignment code. Configure `BHOONIDHI_USERNAME` and `BHOONIDHI_PASSWORD` in the ignored root `.env`; neither credential nor token is accepted in a job payload or logged by this adapter. The refresh requires the saved geometry assessment and existing June 25 event inputs. No provider request was made during CL-D02-008 because the configured credentials were unavailable in this execution environment. The local acquired May/June source rasters and analysis are ignored outputs and are not distributed in Git.

## Reproduced real-data result

The existing real raster files were reused; no satellite imagery was downloaded. Running the existing analysis engine in this checkout produced a 729 × 935 EPSG:32646 grid at 18 m (324 m² per pixel), 635,739 usable pixels, 23,747 unknown pixels within the AOI, and 22,129 outside-AOI pixels. At the exploratory baseline controls (2° local incidence tolerance, validity-aware 3×3 median in dB, pooled Otsu, 95th percentile HH-change cutoff), the engine reported 6,522 potential-new-inundation candidates (2,113,128 m² / 2.113128 km²), 928 potential water-loss candidates (300,672 m²), and 7,537 unresolved transitions (2,441,988 m²). The Flood processor adapter rerun recorded 3.619 seconds. Across the stored 54-case sensitivity grid, HH/HV-supported potential-new area ranged from 763,020 to 3,804,408 m²; the baseline case reported 2,113,128 m². Outputs are local under `experiments/satellite/output/flood/analysis/`: five raster layers, `potential-inundation.geojson`, `flood-analysis.json`, `threshold-sensitivity.json`, and `flood-preview.png`.

Candidate labels are data-defined low-backscatter classes, not validated water labels. Local-incidence and quality masks preserve unknown observations; no unknown pixel is counted as non-water. Relative-orbit metadata and explicit beam/sub-swath identifiers remain unavailable. Reference comparison was temporally incompatible and product-to-product scores are not accuracy validation; independent accuracy validation remains NOT_EXECUTED.

## Checks and isolated local run

From repository root, build the foundation processor image first, then run the Flood overlay:

```sh
docker compose build processor
docker compose -p civiclens-flood -f docker-compose.yml -f backend/domains/flood/docker-compose.override.yml build processor frontend
docker compose -p civiclens-flood -f docker-compose.yml -f backend/domains/flood/docker-compose.override.yml up -d
```

Local image builds require the pinned Matplotlib addition in `processor/app/domains/flood/requirements-flood.txt`; the Flood Dockerfile currently pins it directly. Sign in through the local Keycloak realm using existing development credentials from ignored `.env`. The root dashboard router remains owned by integration; this overlay serves the Flood-specific entrypoint on port 5273. Stop only this project with the same compose arguments plus `down`.

Focused commands:

```sh
JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-25.jdk/Contents/Home mvn -f backend/pom.xml test
PYTHONPATH=processor python -m pytest processor/tests/test_flood_domain.py -q
python -m pytest experiments/satellite/ -q
```

## Shared integration contract changes to schedule

No root-owned/shared implementation files were changed for this task. The backend package scan and Flyway discover the Flood controller and V110 migration. Integration must: (1) add `POST/GET /api/v1/flood/runs` to `docs/api/openapi-v1.yaml` and requirements traceability; (2) launch the processor as `app.domains.flood.runtime:app` for a Flood-specific processor image; (3) add `matplotlib==3.10.1` to the shared processor image dependency build or retain the Flood overlay layer; (4) route the main frontend `/flood` path to `FloodDashboard` if the unified UI is used instead of the isolated Flood entrypoint; and (5) update `ProcessorExecutionCoordinator`/result persistence to emit a domain-specific finding type, geometry and source-observation-linked evidence instead of the foundation `foundation_diagnostic` wrapper. Existing core artifact authorization and SHA-256 persistence are reused, but the diagnostic wrapper currently limits the generic finding/map integration. Full Compose/OIDC/browser/backend/processor end-to-end execution is pending a Docker daemon in this checkout.
