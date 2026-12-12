# Satellite processing environment feasibility

**Task:** CL-D01-003A-DEBUG · **Date:** 2026-12-12 · **Status:** Local Python environment validated; Docker remains a separate blocker.

## Outcome

A project-local Python 3.9.6 environment at `.venv/` successfully imports the requested geospatial stack, performs a NumPy operation and coordinate transform, and writes/reads a temporary GeoTIFF using Rasterio/GDAL. This validates local execution for later small satellite PoCs; it does not validate satellite data acquisition or Docker deployment.

## Reproduction

```sh
MPLCONFIGDIR=work/matplotlib-cache .venv/bin/python experiments/satellite/environment_check.py
MPLCONFIGDIR=work/matplotlib-cache .venv/bin/python -m pytest -q experiments/satellite/test_environment_check.py
```

The matplotlib cache override keeps its generated cache under the workspace because the default home cache location is not writable in this environment.

## Actual package versions

The exact top-level package versions are pinned in [`experiments/satellite/requirements.txt`](../../experiments/satellite/requirements.txt): requests 2.32.5, NumPy 1.26.4, Rasterio 1.4.3, pystac-client 0.8.3, Shapely 2.0.7, pyproj 3.6.1, Matplotlib 3.9.4, pytest 8.3.5. Runtime reported GDAL 3.9.3. This is a temporary Python 3.9 ARM64 PoC specification, not the proposed Python 3.12 application runtime.

## Debugging record

- **Original failure:** `_geotiff_check()` raised `AssertionError` at `assert not path.exists()`.
- **Reproduction:** `.venv/bin/python` invoked `_geotiff_check()` with traceback; failure was at `experiments/satellite/environment_check.py:74`.
- **Expected vs actual:** Code expected the GeoTIFF path to be absent while still inside `TemporaryDirectory`. It actually existed (as required for raster reading); the directory and file were removed only after leaving the context.
- **Root cause:** TemporaryDirectory cleanup was asserted before the context manager performed cleanup. Raster dimensions (4×4), single band, uint16 array/pixel values, EPSG:32643 CRS, affine transform, and NoData value 0.0 all matched.
- **Fix:** Retained the existence check inside the context and moved absence checks after context exit. No pixel/metadata assertion was relaxed.
- **Regression:** `test_environment_check.py` covers GeoTIFF round-trip and temporary cleanup.
- **Final results:** Smoke script 6 passed / 0 failed; focused pytest 2 passed / 0 failed.

## Limitations

- Host interpreter is Python 3.9.6 because Python 3.12 and alternate managers were unavailable. Future production images should use the proposed Python 3.12 and rerun this check there.
- Importing requests emits `NotOpenSSLWarning` because the host Python SSL module uses LibreSSL 2.8.3 while urllib3 v2 expects OpenSSL 1.1.1 or newer. The smoke checks do not exercise HTTPS; provider networking needs a separate compatibility check before data acquisition.
- Docker daemon access remains denied at `/var/run/docker.sock`; this does not block local Python execution.
- No satellite providers or imagery were examined or accessed in this task.
- No model/provider/reasoning-effort identifiers were exposed as reliable execution metadata; no usage row was fabricated.
