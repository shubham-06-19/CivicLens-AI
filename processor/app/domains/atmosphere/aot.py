"""S5P-PAL TROPOMI AOT analysis primitives and product adapter.

This module intentionally supports the AER_OT product only. AOT is a
dimensionless aerosol optical depth column retrieval, not a surface pollutant.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


@dataclass(frozen=True)
class AotGranule:
    scene_id: str
    observed_at: str
    longitude: np.ndarray
    latitude: np.ndarray
    aot: np.ndarray
    qa: np.ndarray
    precision: np.ndarray
    wavelength_nm: float
    units: str
    processing_flags: np.ndarray | None = None


def select_wavelength(values: np.ndarray, wavelengths_nm: np.ndarray, target_nm: float = 494.0) -> np.ndarray:
    """Select the nearest documented product wavelength from the final axis."""
    values = np.asarray(values)
    wavelengths_nm = np.asarray(wavelengths_nm, dtype=float).reshape(-1)
    if values.ndim < 2 or values.shape[-1] != wavelengths_nm.size or not wavelengths_nm.size:
        raise ValueError("AOT wavelength dimension does not match product wavelength coordinates")
    index = int(np.argmin(np.abs(wavelengths_nm - target_nm)))
    return np.asarray(values[..., index], dtype=np.float64)


def valid_aot_mask(aot: np.ndarray, qa: np.ndarray, longitude: np.ndarray,
                   latitude: np.ndarray, minimum_qa: float = 0.5,
                   processing_flags: np.ndarray | None = None) -> np.ndarray:
    """Prefer qa_value; when absent, require exact product flag success (0)."""
    if processing_flags is None:
        aot, qa, longitude, latitude = np.broadcast_arrays(aot, qa, longitude, latitude)
        flag_ok = np.zeros(aot.shape, dtype=bool)
    else:
        aot, qa, longitude, latitude, processing_flags = np.broadcast_arrays(
            aot, qa, longitude, latitude, processing_flags)
        flag_ok = processing_flags == 0
    if not 0 <= minimum_qa <= 1:
        raise ValueError("minimum_qa must be between zero and one")
    quality_ok = np.where(np.isfinite(qa), (qa > minimum_qa) & (qa <= 1), flag_ok)
    return (np.isfinite(aot) & quality_ok
            & np.isfinite(longitude) & np.isfinite(latitude)
            & (longitude >= -180) & (longitude <= 180)
            & (latitude >= -90) & (latitude <= 90))


def aggregate_projected(longitude: np.ndarray, latitude: np.ndarray, values: np.ndarray,
                       valid: np.ndarray, bounds: tuple[float, float, float, float],
                       cell_size_m: int = 5000, target_crs: str = "EPSG:32643") -> dict[str, Any]:
    """Mean-aggregate valid satellite pixel centres into a projected grid.

    Grid cells with no valid source pixel remain NaN. Source observations are
    point-sampled at product pixel centres; this does not claim finer resolution.
    """
    if cell_size_m <= 0:
        raise ValueError("cell_size_m must be positive")
    from pyproj import Transformer

    lon, lat, val, mask = np.broadcast_arrays(longitude, latitude, values, valid)
    transformer = Transformer.from_crs("EPSG:4326", target_crs, always_xy=True)
    x, y = transformer.transform(lon.astype(float), lat.astype(float))
    west, south, east, north = bounds
    corners_x, corners_y = transformer.transform([west, east, east, west], [south, south, north, north])
    left, right = float(np.nanmin(corners_x)), float(np.nanmax(corners_x))
    bottom, top = float(np.nanmin(corners_y)), float(np.nanmax(corners_y))
    width = int(np.ceil((right - left) / cell_size_m))
    height = int(np.ceil((top - bottom) / cell_size_m))
    if width <= 0 or height <= 0 or width * height > 100_000:
        raise ValueError("AOI produces an invalid analysis grid")
    finite_xy = np.isfinite(x) & np.isfinite(y)
    safe_x = np.where(finite_xy, x, left - cell_size_m)
    safe_y = np.where(finite_xy, y, bottom - cell_size_m)
    col = np.floor((safe_x - left) / cell_size_m).astype(np.int64, copy=False)
    row = np.floor((top - safe_y) / cell_size_m).astype(np.int64, copy=False)
    inside = (finite_xy & (lon >= west) & (lon <= east)
              & (lat >= south) & (lat <= north) & (col >= 0) & (col < width)
              & (row >= 0) & (row < height) & mask & np.isfinite(val))
    counts = np.zeros((height, width), dtype=np.uint32)
    sums = np.zeros((height, width), dtype=np.float64)
    if np.any(inside):
        np.add.at(counts, (row[inside], col[inside]), 1)
        np.add.at(sums, (row[inside], col[inside]), val[inside])
    grid = np.full((height, width), np.nan, dtype=np.float32)
    present = counts > 0
    grid[present] = (sums[present] / counts[present]).astype(np.float32)
    return {"values": grid, "counts": counts, "left": left, "top": top,
            "cell_size_m": cell_size_m, "crs": target_crs, "width": width,
            "height": height, "valid_source_pixels": int(inside.sum()),
            "source_pixels_in_aoi": int(((lon >= west) & (lon <= east) & (lat >= south) & (lat <= north)).sum())}


def comparison_support(comparable: int, total: int) -> dict[str, Any]:
    """Conservative exploratory screening, not a scientific validation threshold."""
    if comparable < 0 or total < comparable:
        raise ValueError("Invalid common coverage counts")
    fraction = comparable / total if total else 0.0
    supported = comparable >= 10 and fraction >= 0.10
    return {"status": "DESCRIPTIVE_ONLY" if supported else "INSUFFICIENT_COMMON_COVERAGE",
            "common_fraction": fraction, "minimum_cells": 10, "minimum_fraction": 0.10,
            "trend_validated": False,
            "rule": "Exploratory minimum support for a descriptive difference, not a validated trend threshold."}


def compare_grids(earlier: np.ndarray, later: np.ndarray) -> dict[str, Any]:
    """Compare same-grid AOT summaries over intersecting finite cells only."""
    a, b = np.asarray(earlier, dtype=float), np.asarray(later, dtype=float)
    if a.shape != b.shape:
        raise ValueError("Historical observations must be aligned to identical grids")
    common = np.isfinite(a) & np.isfinite(b)
    delta = np.full(a.shape, np.nan, dtype=np.float32)
    delta[common] = (b[common] - a[common]).astype(np.float32)
    return {"change": delta, "common_mask": common,
            "comparable_cells": int(common.sum()),
            "change_mean": float(np.mean(delta[common])) if common.any() else None,
            "change_median": float(np.median(delta[common])) if common.any() else None}


def _find_variable(group: Any, name: str) -> Any:
    if name in group.variables:
        return group.variables[name]
    for child in group.groups.values():
        try:
            return _find_variable(child, name)
        except KeyError:
            pass
    raise KeyError(name)


def read_granule(path: str | Path, scene_id: str, observed_at: str,
                 target_wavelength_nm: float = 494.0) -> AotGranule:
    """Read product arrays and preserve declared units from a NetCDF-4 granule."""
    try:
        from netCDF4 import Dataset
    except ImportError as exc:
        raise RuntimeError("Install the isolated experiments/atmosphere requirements") from exc
    with Dataset(str(path), "r") as root:
        wavelengths = np.asarray(_find_variable(root, "wavelength")[:], dtype=float).squeeze()
        raw_aot = np.ma.filled(_find_variable(root, "aerosol_optical_thickness")[:], np.nan)
        aot_var = _find_variable(root, "aerosol_optical_thickness")
        aot = select_wavelength(raw_aot, wavelengths, target_wavelength_nm)
        precision = np.ma.filled(_find_variable(root, "aerosol_optical_thickness_precision")[:], np.nan)
        precision = select_wavelength(precision, wavelengths, target_wavelength_nm)
        longitude = np.ma.filled(_find_variable(root, "longitude")[:], np.nan).squeeze()
        latitude = np.ma.filled(_find_variable(root, "latitude")[:], np.nan).squeeze()
        qa_cube = np.ma.filled(_find_variable(root, "qa_value")[:], np.nan)
        qa = select_wavelength(qa_cube, wavelengths, target_wavelength_nm)
        try:
            flag_cube = np.ma.filled(_find_variable(root, "processing_quality_flags")[:], 4294967295)
            processing_flags = select_wavelength(flag_cube, wavelengths, target_wavelength_nm)
        except KeyError:
            processing_flags = None
        units = str(getattr(aot_var, "units", "unknown"))
    # Product variables may retain a length-one time dimension.
    arrays = [np.asarray(x, dtype=float).squeeze() for x in (aot, precision, longitude, latitude, qa)]
    if len({x.shape for x in arrays}) != 1:
        raise ValueError("AOT, QA, geolocation, and precision array shapes differ")
    flags = np.asarray(processing_flags).squeeze() if processing_flags is not None else None
    if flags is not None and flags.shape != arrays[0].shape:
        raise ValueError("Product processing-quality flags do not align with AOT pixels")
    return AotGranule(scene_id, observed_at, arrays[2], arrays[3], arrays[0], arrays[4],
                      arrays[1], float(wavelengths[np.argmin(abs(wavelengths-target_wavelength_nm))]), units, flags)
