# Development intelligence

Development is an exploratory, evidence-backed spectral-change workflow. Projects belong to authorized AOIs. Sites are named points within the project AOI; a selected site identifies the record and does not shrink the analysis footprint. Declared milestones are immutable, versioned records. The comparison reports their timing relative to the observations, without inferring milestone completion.

## Workflow

Analysts create a project, optionally add sites and declared milestone versions, then submit two ordered dates and a threshold. Dates must be within five years of one another and the AOI must span at most 0.2 degrees in either direction. The asynchronous job searches Earth Search Sentinel-2 L2A, selects same-platform/tile/processing-baseline scenes and checks orbit metadata when present. Missing or incompatible scenes fail explicitly. Cloud cover is a scene-level selection filter; pixel-level SCL and raster masks determine usable coverage.

The processor reads bounded COG windows for B04, B08, B11 and SCL. It applies the STAC scale and offset once, averages continuous bands to the SWIR grid and uses nearest-neighbour for SCL. It retains conservative validity masks. Only SCL 4, 5 and 6 are accepted, with nonfinite or negative reflectance and near-zero denominators excluded. NDBI is (B11 − B08)/(B11 + B08); NDVI is (B08 − B04)/(B08 + B04). A changed pixel meets or exceeds the threshold in absolute NDBI or NDVI change. A built-up candidate additionally requires increasing NDBI by the threshold, positive later NDBI and decreasing NDVI by at least half the threshold. Sensitivity is reported at 0.05, 0.10, 0.15 and 0.20. Unknown and outside-AOI pixels remain distinct. Areas use the projected pixel determinant.

Outputs include a class raster, NDBI difference raster, EPSG:4326 change polygons, JSON, comparison preview and three map layers. The backend verifies and persists artifacts, source evidence and an exploratory finding through the shared job lifecycle. Authorized reviewers can attach a JPEG/PNG with attribution and an authorization attestation, then record a version-checked review. Photos are size/dimension bounded and re-encoded without original metadata.

## Interpretation and attribution

The output is EXPLORATORY_ONLY. Bare soil, moisture, illumination and seasonal vegetation can resemble built-up change. No independent construction labels were validated. The workflow does not establish construction, completion percentage, expenditure, legality or structural quality. Report common valid coverage, acquisition dates, grid resolution and unverified orbit information alongside any result. Sites do not establish a surveyed boundary.

Contains modified Copernicus Sentinel data, processed by CivicLens using Element 84 Earth Search. See the [Copernicus data terms](https://dataspace.copernicus.eu/terms-and-conditions) and [Sentinel legal notice](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice). Preserve source IDs, observation dates and attribution with derived outputs.

## Integration handoff

- V180 is within the reserved Development V180–V189 migration band. Flyway owns migration execution. Spring scans the Development controller, result mapper and persistence hook under `ai.civiclens.domains.development`.
- In `processor/app/main.py`, import `register_development` from `app.domains.development.processor` and call `register_development(registry)` after registry initialization. The optional `app.domains.development.bootstrap:app` entry point registers it for an isolated launch.
- Add `development` to the trusted-AOI injection list in `ProcessorExecutionCoordinator` alongside Water, Flood, Heat and Atmosphere. The Development controller already supplies the authorized stored AOI.
- In `frontend/src/main.tsx`, lazy-load `features/development/DevelopmentDashboard`, add a `development` route and remove Development from the placeholder list. The shell already lists the route.
- Use the existing shared artifact volume, processor authentication and network access to Earth Search and the public Sentinel COG hosts. Optional `DEVELOPMENT_CACHE_ROOT` points to an operator-controlled directory of raw DN windows by scene ID, with matching `metadata.json` and optional `red.tif`, `nir.tif`, `swir16.tif`, `scl.tif`. Cache contents stay local. Missing band files are read remotely.
- API routes under `/api/v1/development` cover areas, projects, project sites and milestones, analysis submission/history/detail, photo attachment and review. Submission requires an Idempotency-Key. Photo upload uses an octet stream with `X-Photo-Authorized: true` and URL-encoded `X-Photo-Attribution`. Artifact downloads use the existing authorized artifact endpoint. Project access follows AOI ownership or administrator access.

Shared registration changes are intentionally left to integration ownership. The dashboard component and processor were tested independently; the shared application route and registration have not been deployed in this branch.

## Verification

Run `JAVA_HOME=<java-25-home> mvn -f backend/pom.xml clean verify`, the opt-in `DevelopmentPostgisTest` against PostGIS 17/3.5 with `-Dciviclens.db.integration=true`, processor pytest, and frontend typecheck, lint, test and build. The real-pair validator is `python -m app.domains.development.validate_pair --baseline-cache <raw-window-directory> --event-cache <raw-window-directory> --output <local-artifact-root>`. It requires the recorded Powai window metadata and network access for STAC and missing bands. It checks artifact hashes, raster grids, polygon validity and count/area conservation. Keep outputs outside source control. Actual results are in [CL-D03-018](../../../evidence/CL-D03-018.md).
