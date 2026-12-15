# Satellite processing environment

This directory holds isolated technical experiments, not production application code. The initial environment uses the host's Python 3.9.6 because Python 3.12 and alternate environment managers were not present. Production target remains Python 3.12.

## Create and use the local environment

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r experiments/satellite/requirements.txt
python experiments/satellite/environment_check.py
```

The `.venv/` directory is local and ignored by Git. `requirements.txt` pins the exact versions actually installed in the temporary Python 3.9 ARM64 PoC environment. Dependencies are installed only into that environment. No AI frameworks or models are included.

## Smoke test

`environment_check.py` prints an individual PASS/FAIL for interpreter version, required imports, NumPy arithmetic, Rasterio/GDAL, WGS84-to-UTM conversion, and temporary GeoTIFF dimensions, CRS, pixel values, transform, and cleanup. It exits nonzero if any check fails. `test_environment_check.py` is the focused regression test for the round trip and temporary file cleanup. The test raster is temporary synthetic data and is not satellite evidence.

### Validated environment (2026-12-12)

The smoke script reported 6 passed and 0 failed; the focused pytest file reported 2 passed and 0 failed. Runtime GDAL was 3.9.3. See [`environment-feasibility.md`](../../docs/feasibility/environment-feasibility.md) and [`evidence/CL-D01-003A.md`](../../evidence/CL-D01-003A.md) for debugging details and limitations. Docker remains a separate unresolved deployment blocker; local Python execution is validated.

## Sentinel-2 catalogue discovery

Run the bounded Powai query (metadata only; no imagery download):

```sh
MPLCONFIGDIR=work/matplotlib-cache .venv/bin/python experiments/satellite/catalog_search.py
MPLCONFIGDIR=work/matplotlib-cache .venv/bin/python -m pytest -q experiments/satellite/test_catalog_search.py experiments/satellite/test_environment_check.py
```

The default search uses Earth Search v1, `sentinel-2-l2a`, bbox `72.895,19.115,72.925,19.140`, dates `2025-01-01` through `2025-03-31`, at most 20% scene cloud, and at most five results. Override these with `--endpoint`, `--collection`, `--bbox`, `--start`, `--end`, `--max-cloud`, `--limit`, and `--output`.

Actual scene metadata is written to ignored `experiments/satellite/output/catalogue-results.json`. The non-sensitive source manifest is tracked at `datasets/manifests/satellite-sources.json`. The five queried items identify `green` (B03), `nir` (B08), and `scl` quality assets. This validates catalogue discovery only, not raster reading, water detection, or measured lake extent.

## Real raster-window acquisition

Run `.venv/bin/python experiments/satellite/raster_acquisition.py` to choose the lowest-cloud scene from the saved catalogue results and read only the AOI windows from its COG assets. Outputs are local and ignored under `experiments/satellite/output/rasters/`. Green is the reference grid; NIR is bilinearly resampled to it, while categorical SCL uses nearest-neighbour. Reflectance scale/offset are retained as metadata and not applied to stored values. Run all checks with `.venv/bin/python -m pytest -q experiments/satellite/test_*.py`.

Validated acquisition: scene `S2C_43QBB_20250312_0_L2A`, 2025-03-12, 319×281 at 10 m, EPSG:32643, 8.711 seconds. All three rasters align; data are uint16 for reflectance and uint8 for SCL.

## Exploratory water analysis

Run `.venv/bin/python experiments/satellite/water_detection.py`. A corrected validity review confirmed source scale 0.0001 and offset -0.1. Since NDWI is bounded only when both corrected reflectances are non-negative, negative-reflectance cells are preserved as unknown rather than clipped; denominators at or below float32 epsilon are also unknown to avoid unstable division. Only one-epsilon negative rounding residues are normalized to zero for calculation. On the real March 12 scene this retained 14,852 valid cells and excluded 74,188 negative-reflectance cells; 93 float32 roundoff-sized band values were normalized to zero; no valid NDWI was outside [-1,1]. Threshold 0.0 classified 17 cells (1,700 m²) at 16.5687% valid coverage. March 22 retained 18,570 cells, excluded 70,453 negative-reflectance cells, normalized 62 roundoff-sized values, and classified 36 water cells (3,600 m²) at 20.7164% coverage. These low-coverage outputs supersede the earlier broad-area claim and remain exploratory; the AOI includes non-lake land. Outputs are ignored under `output/water/`.

## Historical water comparison

Run `.venv/bin/python experiments/satellite/water_comparison.py`. Corrected March 12/March 22 masks have 14,423 common valid cells (16.0901% coverage). At threshold 0.0, earlier/later water area within that common mask is 1,500/3,400 m²; stable water is 1,200 m², expansion 2,200 m², depletion 300 m², and net change +1,900 m². Area conservation passed. Unknown remains distinct from non-water and no area is extrapolated. This supersedes the earlier 99.3061%-coverage result, which included negative corrected reflectance. No validated lake boundary was used, so results are not lake-specific; see [`water-comparison.md`](../../docs/algorithms/water-comparison.md). Outputs remain ignored under `output/historical/comparison/`.

## EOS-04 Flood PoC (exploratory only)

The Flood experiment uses two authenticated Bhoonidhi EOS-04 MRS Level-2B observations over `[94.85, 27.35, 94.98, 27.50]`: the repeat-cycle baseline from 2024-05-22 and event observation from 2024-06-25. `bhoonidhi_client.py` handles authentication and bounded ZIP-member byte ranges; `flood_raster_acquisition.py` extracts selected members, applies product Gamma0 calibration, crops and aligns rasters; `flood_detection.py` creates exploratory classes and area summaries. Flood and test outputs are under ignored `experiments/satellite/output/`.

Calibration uses the EOS-04 Level-2B product formula `(DN² - IMAGE_NOISE_BIAS_pol) / 10^(Calibration_Constant_Gamma0_pol_dB / 10)` and outputs dimensionless linear Gamma0. Noise-bias subtraction can produce negative values; they are retained, while logarithmic conversion is limited to positive values. Product quality code 128 is valid, 16 is layover, 64 is radar shadow, and 0 is outside coverage. Common-valid masks, local-incidence-angle compatibility, AOI membership and log-domain validity are applied before classification.

Reproduce the deterministic analysis from already acquired local imagery with:

```sh
.venv/bin/python -B experiments/satellite/flood_detection.py
.venv/bin/python -m pytest experiments/satellite/ -q
```

The selected exploratory settings are dual-polarization HH/HV Otsu thresholds (-13.5087 / -19.3570 dB), a validity-aware 3×3 median in dB, 2° local-incidence-angle difference, and an HH-change cutoff of 5.1628 dB (P95). On the existing 729 × 935 grid (EPSG:32646, 18 m, 324 m²/pixel), the result labels 6,522 pixels / 2,113,128 m² as **potential** newly inundated, 928 pixels / 300,672 m² as potential loss, and 23,747 AOI pixels as unknown. A further 7,537 pixels / 2,441,988 m² are unresolved transitions. The AOI contains 659,486 pixel centers; 635,739 were usable after all analysis masks. Area is not extrapolated through unknowns or outside the AOI. See [`flood-detection.md`](../../docs/algorithms/flood-detection.md) and the consolidated [`CL-D01-003F evidence`](../../evidence/CL-D01-003F.md).

Flood status is **EXPLORATORY_ONLY**. The independent GFM cross-product comparison used a reference six calendar days later and showed substantial disagreement; it is not accuracy validation. Independent accuracy validation is **NOT_EXECUTED**. No floodplain-specific boundary, ground truth, forecast, causal explanation or production service is claimed. Relative-orbit metadata and explicit beam/sub-swath identifiers were unavailable. Earlier Microsoft Planetary Computer Sentinel-1 RTC asset signing returned HTTP 404; Bhoonidhi EOS-04 access was used instead. Credentials, original products, GFM data, and generated rasters/analysis outputs remain local and ignored.

## Landsat surface-temperature acquisition (Heat feasibility)

Run `.venv/bin/python -B experiments/satellite/heat_raster_acquisition.py` to query the March–May 2025 Landsat C2 L2SP collection and read only the Powai AOI windows. The Earth Search Landsat assets are requester-pays, so this environment used one Microsoft Planetary Computer fallback and a short-lived SAS token kept in memory. The selected Landsat 8 scene `LC08_L2SP_148047_20250309_02_T1` (2025-03-09, 1.49% scene cloud) has ST_B10 (`lwir11`), QA_PIXEL and ST_QA-equivalent (`qa`) assets. ST_B10 is converted once with USGS Collection 2 formula `DN * 0.00341802 + 149.0` to Kelvin; the `surface-temperature-dn.tif` remains unscaled. The saved uncertainty layer uses the metadata scale 0.01 K. Outputs and metadata are ignored under `output/heat/rasters/`. All 10,152 AOI pixels passed the selected QA flags in this observation. Existing Sentinel-2 scene `S2C_43QBB_20250312_0_L2A` is 3 days later and is used by the Heat analysis below. Acquisition details are in [`CL-D01-003G-01 evidence`](../../evidence/CL-D01-003G-01.md).

## Heat analysis PoC

`heat_vegetation_acquisition.py` reads only B04, B08 and SCL AOI windows for the existing March 12 Sentinel-2 scene. `heat_analysis.py` converts the already-scaled Landsat Kelvin raster to Celsius by subtracting 273.15 only, applies QA_PIXEL validity, excludes the Landsat water flag from relative land-hotspot thresholding, and calculates NDVI from Sentinel-2 reflectance using scale 0.0001 and offset -0.1 exactly once. Optical bands are averaged to the 30 m Landsat grid; SCL uses nearest-neighbour and retains only classes 4 and 5 for land NDVI.

On Landsat scene `LC08_L2SP_148047_20250309_02_T1`, temperature min/mean/median/max were 30.2864/38.5488/38.7973/51.9395 °C across 10,152 valid cells. Relative land P90 was 47.1731 °C and identified 277 cells (249,300 m²). Sentinel-2 scene `S2C_43QBB_20250312_0_L2A` is three days later; 2,762 common valid cells had NDVI median 0.5788. The exploratory P90-hot/P25-low-NDVI overlap was 124 cells (111,600 m²). These are relative analytical findings, not validated heat-risk zones. LST is not air temperature or personal exposure. See [`heat-analysis.md`](../../docs/algorithms/heat-analysis.md) and [consolidated Heat evidence](../../evidence/CL-D01-003G.md). Analysis outputs remain local and ignored under `output/heat/analysis/`.
