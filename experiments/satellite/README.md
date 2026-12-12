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
