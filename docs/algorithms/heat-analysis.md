# Heat surface-temperature and vegetation PoC

## Scope

This is a deterministic, single-date, small-AOI PoC. It uses Landsat 8 Collection 2 Level-2 surface temperature for Powai on 2025-03-09 and Sentinel-2 L2A reflectance from 2025-03-12. The three-day date difference is reported because land cover and atmospheric conditions can change between observations.

The acquired Landsat Kelvin raster already contains the one-time Collection 2 scale conversion (`DN × 0.00341802 + 149`). The analysis converts it to Celsius by subtracting 273.15 only; it does not apply the DN scale again. QA_PIXEL bits 0–5 exclude fill, dilated cloud, cirrus, cloud, cloud shadow, and snow/ice. The water bit (7) excludes QA-identified water cells from the relative land-hotspot population. ST_QA is retained as source uncertainty metadata and is not used to claim a validated temperature uncertainty model.

Sentinel-2 B04 and B08 stored reflectance values use `reflectance = DN × 0.0001 - 0.1`, applied once. Negative reflectance and nonpositive or near-zero band sums are rejected before NDVI division. SCL is resampled with nearest-neighbour. Classes 4 (vegetation) and 5 (bare soil) are accepted; class 6 water and cloud, shadow, snow, unclassified, and no-data classes are excluded. Red/NIR values are aggregated to the Landsat grid with average resampling. The resulting analysis remains on the 30 m thermal grid; it does not imply 10 m or 20 m thermal detail.

Relative hotspots are valid land pixels at or above the AOI land-temperature 90th percentile. Low vegetation is at or below the NDVI 25th percentile among common valid land observations. Their overlap is descriptive and does not establish causal relationships or individual heat exposure.

## Reproduction

```sh
.venv/bin/python -B experiments/satellite/heat_vegetation_acquisition.py
MPLCONFIGDIR=work/matplotlib-cache .venv/bin/python -B experiments/satellite/heat_analysis.py
.venv/bin/python -m pytest experiments/satellite/ -q
```

The vegetation command reads only B04, B08 and SCL windows for the already selected S2 scene. Local acquisitions and analysis outputs under `experiments/satellite/output/heat/` are ignored by Git.

## Observed PoC results

The Landsat grid is 108 × 94, EPSG:32643, 30 m. All 10,152 pixels passed the available QA/read-mask checks. Celsius statistics were min 30.2864, max 51.9395, mean 38.5488, median 38.7973, p05 30.9153, and p95 46.3135. The land-only P90 hotspot threshold was 47.1731 °C, yielding 277 cells (249,300 m²).

The Sentinel-2 B04/B08 windows were 319 × 281 at 10 m and SCL was 159 × 140 at 20 m, all EPSG:32643. After aggregation and quality filtering, 2,762 pixels had valid NDVI on the common thermal grid. NDVI min/max/mean/median were -0.0292/0.9996/0.5842/0.5788. The P25 low-vegetation threshold was 0.3899. The exploratory overlap contained 124 cells (111,600 m²).

## Limitations

- One Landsat date cannot establish a heat trend; no forecasting or historical comparison is included.
- Surface temperature is not air temperature, personal exposure, or a health-risk assessment.
- Relative thresholds are AOI-specific and have not been independently validated.
- The Sentinel-2 observation is three days later than Landsat.
- Optical and SCL pixels were aggregated/resampled to the 30 m thermal grid.
- No lake/land boundary was independently validated; the water exclusion uses only Landsat QA_PIXEL's water flag.
- Earth Search's Landsat assets were requester-pays. A single Microsoft Planetary Computer fallback was used for the already acquired Landsat windows; no complete scenes were downloaded.

See [consolidated Heat PoC evidence](../../evidence/CL-D01-003G.md) and the separate [acquisition record](../../evidence/CL-D01-003G-01.md).
