#!/usr/bin/env python3
"""Smoke-test the isolated satellite-processing Python environment."""

from __future__ import annotations

import json
import platform
import tempfile
from pathlib import Path

import matplotlib
import numpy as np
import pyproj
import pytest
import rasterio
import requests
import shapely
from rasterio.transform import from_origin


def main() -> None:
    results = []

    def check(name, operation):
        try:
            detail = operation()
            results.append((name, True, detail))
        except Exception as exc:
            results.append((name, False, f"{type(exc).__name__}: {exc}"))

    check("Python version", lambda: platform.python_version())
    check("Required library imports", lambda: {
        "requests": requests.__version__, "numpy": np.__version__,
        "rasterio": rasterio.__version__, "pystac_client": __import__("pystac_client").__version__,
        "shapely": shapely.__version__, "pyproj": pyproj.__version__,
        "matplotlib": matplotlib.__version__, "pytest": pytest.__version__,
    })
    check("NumPy numerical operations", lambda: _numpy_check())
    check("Rasterio/GDAL availability", lambda: f"Rasterio {rasterio.__version__}; GDAL {rasterio.__gdal_version__}")
    check("EPSG:4326 to EPSG:32643 coordinate transformation", lambda: _coordinate_check())
    check("Temporary GeoTIFF write/read, metadata and cleanup", lambda: _geotiff_check())

    for name, passed, detail in results:
        print(f"{'PASS' if passed else 'FAIL'}: {name} — {detail}")
    print(f"TOTAL: {sum(passed for _, passed, _ in results)} passed, {sum(not passed for _, passed, _ in results)} failed")
    if any(not passed for _, passed, _ in results):
        raise SystemExit(1)


def _numpy_check():
    assert np.array_equal(np.array([1, 2, 3]) * 2, np.array([2, 4, 6]))
    return "[2, 4, 6]"


def _coordinate_check():
    x, y = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True).transform(72.9, 19.1)
    assert np.isfinite(x) and np.isfinite(y)
    return f"E={x:.3f}, N={y:.3f}"


def _geotiff_check():
    sample = np.arange(16, dtype="uint16").reshape(4, 4)
    with tempfile.TemporaryDirectory(prefix="civiclens-raster-smoke-") as directory:
        path = Path(directory) / "smoke.tif"
        transform = from_origin(500000, 2200000, 10, 10)
        with rasterio.open(path, "w", driver="GTiff", height=4, width=4, count=1,
                           dtype=sample.dtype, crs="EPSG:32643", transform=transform, nodata=0) as ds:
            ds.write(sample, 1)
        with rasterio.open(path) as ds:
            assert ds.width == 4 and ds.height == 4
            assert ds.crs.to_epsg() == 32643
            assert np.array_equal(ds.read(1), sample)
            assert ds.transform == transform
        assert path.exists(), "GeoTIFF must remain available until its temporary directory closes"
        assert path.stat().st_size > 0
    assert not path.exists(), "GeoTIFF should be removed with its temporary directory"
    assert not Path(directory).exists(), "Temporary directory should be removed"
    return "4x4, EPSG:32643, values and transform verified; temporary directory removed"


if __name__ == "__main__":
    main()
