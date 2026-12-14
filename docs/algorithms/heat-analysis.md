# Heat surface-temperature and vegetation analysis

## Status

The Heat implementation remains **EXPLORATORY_ONLY**. It computes surface temperature and vegetation indices from observations; it is not air temperature, individual exposure, validated health risk or a causal heat/vegetation assessment. Historical trends and recommendations are not implemented.

## Scope

This is a deterministic, single-date, small-AOI PoC. It uses Landsat 8 Collection 2 Level-2 surface temperature for Powai on 2025-03-09 and Sentinel-2 L2A reflectance from 2025-03-12. The three-day date difference is reported because land cover and atmospheric conditions can change between observations.

The acquired Landsat Kelvin raster already contains the one-time Collection 2 scale conversion (`DN × 0.00341802 + 149`). The analysis converts it to Celsius by subtracting 273.15 only; it does not apply the DN scale again. QA_PIXEL bits 0–5 exclude fill, dilated cloud, cirrus, cloud, cloud shadow, and snow/ice. The water bit (7) excludes QA-identified water cells from the relative land-hotspot population. ST_QA is retained as source uncertainty metadata and is not used to claim a validated temperature uncertainty model.

Sentinel-2 B04 and B08 stored reflectance values use `reflectance = DN × 0.0001 - 0.1`, applied once. Negative reflectance and nonpositive or near-zero band sums are rejected before NDVI division. SCL is resampled with nearest-neighbour. Classes 4 (vegetation) and 5 (bare soil) are accepted; class 6 water and cloud, shadow, snow, unclassified, and no-data classes are excluded. Red/NIR values are aggregated to the Landsat grid with average resampling. The resulting analysis remains on the 30 m thermal grid; it does not imply 10 m or 20 m thermal detail.

Relative hotspots are valid land pixels at or above the AOI land-temperature 90th percentile. Low vegetation is at or below the NDVI 25th percentile among common valid land observations. Their overlap is descriptive and does not establish causal relationships or individual heat exposure.

## Reproduction

```sh
PYTHONPATH=processor /path/to/python -m app.domains.heat.run_cached \
  --input-root experiments/satellite/output/heat \
  --output-root experiments/satellite/output/heat
```

The processor acquisition adapter retains bounded Landsat and Sentinel-2 STAC window access for date-driven jobs. It uses Earth Search first and a single signed Planetary Computer fallback for requester-pays Landsat assets. This session executed the cached-data path, not a new provider request. See the task-specific [Heat execution record](../../evidence/CL-D02-009.md).

The vegetation command reads only B04, B08 and SCL windows for the already selected S2 scene. Local acquisitions and analysis outputs under `experiments/satellite/output/heat/` are ignored by Git.

## Observed PoC results

The existing pre-task PoC outputs reported a 108 × 94, EPSG:32643, 30 m thermal raster with 10,152 valid pixels; see CL-D01-003G evidence for those results. The new execution clips with `geometry_mask(all_touched=False)` to the requested WGS84 AOI polygon, so its denominator is 9,711 pixel centres. All 9,711 thermal cells passed QA and the configured ST_QA ≤3 K mask. Celsius statistics were min 30.2864, max 51.9395, mean 38.4038, median 38.6742, p05 30.8982, and p95 46.2503. Land-only P90 was 44.8362 °C, yielding 890 cells (801,000 m²).

For the new execution, NDVI was valid in 2,670 pixels on the common thermal grid (27.4946% of the clipped AOI grid). The NDVI median was 0.5814; P25 low-vegetation threshold was 0.3922. Hot/low-vegetation overlap contained 239 cells (215,100 m²). The previously recorded 2,762 valid NDVI pixels and 124-cell overlap used a different AOI pixel denominator and remain historical PoC results, not the output of this feature run.

## Limitations

- One Landsat date cannot establish a heat trend; no forecasting or historical comparison is included.
- Surface temperature is not air temperature, personal exposure, or a health-risk assessment.
- Relative thresholds are AOI-specific and have not been independently validated.
- The Sentinel-2 observation is three days later than Landsat.
- Optical and SCL pixels were aggregated/resampled to the 30 m thermal grid.
- No lake/land boundary was independently validated; the water exclusion uses only Landsat QA_PIXEL's water flag.
- Earth Search's Landsat assets were requester-pays. A single Microsoft Planetary Computer fallback was used for the already acquired Landsat windows; no complete scenes were downloaded.

See [consolidated Heat PoC evidence](../../evidence/CL-D01-003G.md) and the separate [acquisition record](../../evidence/CL-D01-003G-01.md).
