# Heat processor vertical slice

This Heat-owned processor consumes dated AOI requests, obtains bounded Landsat Collection 2 L2SP and Sentinel-2 STAC raster windows, applies the source scale metadata once, performs masked thermal/NDVI analysis, and emits provenance-bearing findings and artifacts. It is **EXPLORATORY_ONLY**.

## Request

The foundation request remains `POST /api/v1/heat/analyses` with `areaId`, `parameterVersion` and parameters:

```json
{"startDate":"2025-03-01","endDate":"2025-05-31","temperaturePercentile":90,"vegetationPercentile":25,"maximumUncertaintyK":3,"maximumTemporalOffsetDays":5,"maximumCloudPercent":20,"acquire":true,"aoiGeoJson":{"type":"Polygon","coordinates":[[[72.895,19.115],[72.925,19.115],[72.925,19.140],[72.895,19.140],[72.895,19.115]]]}}
```

The shared backend must load the geometry for `areaId`, replace any client-supplied geometry with that trusted polygon, and enforce AOI authorization before dispatch. Parameters allow dates up to 371 days and percentiles strictly within (0,100). The UI uses a date-based request and polls the existing durable job endpoint.

## Processing

- `acquisition.py` does bounded STAC POST searches to Earth Search for `landsat-c2-l2` and `sentinel-2-l2a`; Landsat candidates require L2SP and `lwir11`, `qa_pixel`, `qa`. It reads AOI raster windows only. If Landsat assets advertise requester-pays and AWS signing is absent, it makes one Planetary Computer catalogue fallback and obtains its short-lived SAS token in memory. Signed URLs and credentials are not stored in metadata or emitted in errors.
- Landsat ST_B10 uses its STAC `raster:bands` scale/offset (Collection 2 `DN × 0.00341802 + 149 K` for the validated scene); ST_QA uses its product scale. NDVI uses Sentinel-2 `DN × 0.0001 - 0.1`, once. ST_B10 is converted from already-scaled Kelvin to Celsius by subtracting 273.15 only.
- QA_PIXEL bits 0–5 invalidate fill, dilated cloud, cirrus, cloud, shadow and snow/ice. ST_QA over 3 K is excluded by default. QA water bit 7 is excluded from hotspot percentile population. SCL classes 4 and 5 are accepted; SCL 6 (water) and other classes are unknown. Red/NIR aggregate to the Landsat grid with average resampling; SCL uses nearest-neighbour. NDVI requires finite nonnegative reflectance and a positive denominator.
- A default P90 land-temperature threshold and P25 NDVI threshold define relative hotspot and low-vegetation classes. A 5-day maximum source-date difference is recorded; incompatible dates yield no overlap class, not a negative finding.

## Outputs

Per execution: `analysis.json`, `temperature-celsius.tif`, `temperature-uncertainty-k.tif`, `ndvi.tif`, `hotspot-mask.tif`, `hot-low-vegetation-mask.tif`, `quality-mask.tif`, hotspot/overlap GeoJSON in EPSG:4326, PNG layer overlays and `heat-preview.png`. Unknown pixels use NoData/category 255; all raster products share the Landsat 30 m grid. Plugin output artifacts include size/hash references. `HeatResultMapper` converts the summary, artifacts and source dates/license attribution to the frozen generic finding/evidence callback DTO; `HeatAnalysisPersistenceService` stores the Heat summary in schema `heat`.

Run the cached, already acquired Powai inputs without network access:

```sh
PYTHONPATH=processor /path/to/python -m app.domains.heat.run_cached \
  --input-root experiments/satellite/output/heat \
  --output-root experiments/satellite/output/heat
```

For integration, the private processor app can add this module with `from app.domains.heat.plugin import register; register(registry)`. The isolated Compose definition is `infrastructure/deployment/heat/compose.yaml`; it exposes no host port and its service port 8000 stays on a Compose bridge network.

## UI

`frontend/src/features/heat/HeatDashboard.tsx` submits against the shared API and retrieves authorized artifact bytes using the existing artifact-content endpoint. It offers temperature, NDVI, relative hotspot and overlap image layers on a MapLibre image source and displays source dates and summary measures.

## Existing-data result

Validated execution record: [CL-D02-009](../../../../evidence/CL-D02-009.md). Local outputs and source rasters are ignored by Git. In the execution recorded there, a pixel-centre AOI polygon rasterization produced 9,711 thermal grid cells (all valid), 2,670 valid NDVI/common cells (27.4946% of the clipped AOI grid), 890 relative hotspot cells (801,000 m²), and 239 hot/low-vegetation cells (215,100 m²). Source dates were 2025-03-09 and 2025-03-12. These are exploratory measurements, not independently validated heat risk.

## Integration gaps

Do not merge as a complete user-facing vertical slice until shared owners: (1) register Heat in `processor/app/main.py` (or retain the included isolated app), (2) enrich the processor request with database-trusted AOI geometry and source observation metadata, (3) dispatch Heat results through `HeatResultMapper.callbackResult` and persist the Heat record transactionally beside generic result records, and (4) route `/heat` to `HeatDashboard` while passing the selected authenticated AOI. These are shared registration changes; this branch intentionally does not edit foundation-owned files. No real provider query, remote download, OIDC job dispatch, callback persistence, or browser/API runtime was performed in this session.
