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

Run `.venv/bin/python experiments/satellite/water_detection.py`. On the acquired scene, threshold 0.0 yielded 7,737 water pixels (773,700 m² / 0.7737 km²) among 89,037 valid pixels (602 unknown). Sensitivity from NDWI thresholds -0.1 through 0.3 was non-increasing. These exploratory values are not accuracy-validated, and the AOI includes land outside the lake. Outputs are ignored under `output/water/`.

## Historical water comparison

Run `.venv/bin/python experiments/satellite/water_comparison.py`. Existing observation masks are ordered by date and compared only on their common valid pixels; unknown remains distinct from non-water. For March 12 and March 22, 2025 scenes, the exploratory threshold 0.0 yielded 89,017 comparable pixels (99.3061% coverage), earlier/later water area 773,400/717,600 m², expansion 206,700 m², depletion 262,500 m², and net -55,800 m² (-7.2149%). No validated lake boundary was used, so results are not lake-specific; see [`water-comparison.md`](../../docs/algorithms/water-comparison.md). Outputs remain ignored under `output/historical/comparison/`.
