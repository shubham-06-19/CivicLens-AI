#!/usr/bin/env python3
"""Exploratory Landsat surface temperature and Sentinel-2 vegetation analysis."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.features import shapes
from rasterio.warp import reproject
from shapely.geometry import mapping, shape
from shapely.ops import transform as geom_transform

ROOT = Path("experiments/satellite/output/heat")
RAS = ROOT / "rasters"
VEG = ROOT / "vegetation"
OUT = ROOT / "analysis"
S2_SCENE = "S2C_43QBB_20250312_0_L2A"
ST_SCENE = "LC08_L2SP_148047_20250309_02_T1"
REFLECTANCE_SCALE = 0.0001
REFLECTANCE_OFFSET = -0.1
QA_EXCLUDE_BITS = sum(1 << bit for bit in range(6))


def kelvin_to_celsius(kelvin, valid=None):
    values = np.asarray(kelvin, dtype=np.float32)
    result = values - np.float32(273.15)
    if valid is not None:
        result = np.where(np.asarray(valid, dtype=bool), result, np.nan)
    return result


def qa_valid(qa, qa_read_mask=None):
    valid = (np.asarray(qa, dtype=np.uint16) & QA_EXCLUDE_BITS) == 0
    if qa_read_mask is not None:
        valid &= np.asarray(qa_read_mask, dtype=bool)
    return valid


def land_valid(qa, valid):
    """Exclude Landsat QA_PIXEL water-flagged cells from relative land hotspots."""
    return np.asarray(valid, dtype=bool) & ((np.asarray(qa, dtype=np.uint16) & (1 << 7)) == 0)


def ndvi(red_dn, nir_dn, valid, scale=REFLECTANCE_SCALE, offset=REFLECTANCE_OFFSET):
    red = np.asarray(red_dn, dtype=np.float32) * np.float32(scale) + np.float32(offset)
    nir = np.asarray(nir_dn, dtype=np.float32) * np.float32(scale) + np.float32(offset)
    denominator = nir + red
    # Negative atmospherically corrected reflectance is not meaningful for this
    # ratio; requiring positive sum also prevents unstable near-zero division.
    ok = (np.asarray(valid, dtype=bool) & np.isfinite(red) & np.isfinite(nir)
          & (red >= 0) & (nir >= 0) & (denominator > 1e-6))
    result = np.full(red.shape, np.nan, dtype=np.float32)
    result[ok] = (nir[ok] - red[ok]) / denominator[ok]
    return result, ok


def classify_hotspots(temp_c, valid, vegetation=None, temp_percentile=90, ndvi_percentile=25):
    temperatures = np.asarray(temp_c, dtype=np.float32)
    mask = np.asarray(valid, dtype=bool) & np.isfinite(temperatures)
    if not mask.any():
        raise ValueError("no valid temperature observations")
    threshold = float(np.percentile(temperatures[mask], temp_percentile))
    hot = mask & (temperatures >= threshold)
    result = {"temperature_threshold_c": threshold, "temperature_percentile": temp_percentile,
              "hot_mask": hot, "valid_mask": mask}
    if vegetation is not None:
        values = np.asarray(vegetation, dtype=np.float32)
        common = mask & np.isfinite(values)
        if not common.any():
            raise ValueError("no common valid vegetation observations")
        ndvi_threshold = float(np.percentile(values[common], ndvi_percentile))
        result.update({"vegetation_threshold_ndvi": ndvi_threshold,
                       "vegetation_percentile": ndvi_percentile,
                       "common_valid_mask": common,
                       "hot_low_vegetation_mask": common & hot & (values <= ndvi_threshold)})
    return result


def _load(path):
    with rasterio.open(path) as dataset:
        return (dataset.read(1), dataset.read_masks(1) > 0, dataset.profile.copy(),
                dataset.transform, dataset.crs, dataset.nodata)


def _stats(values):
    values = np.asarray(values)
    if values.size == 0:
        raise ValueError("statistics require at least one valid observation")
    return {"minimum": float(np.min(values)), "maximum": float(np.max(values)),
            "mean": float(np.mean(values)), "median": float(np.median(values)),
            "p05": float(np.percentile(values, 5)), "p95": float(np.percentile(values, 95)),
            "valid_pixels": int(values.size)}


def _warp(array, valid, source_transform, source_crs, destination_profile, resampling, nodata):
    """Warp data and validity separately; invalid sources cannot become valid outputs."""
    height, width = destination_profile["height"], destination_profile["width"]
    continuous = resampling == Resampling.average
    dtype = np.float32 if continuous else array.dtype
    source = np.asarray(array, dtype=dtype)
    destination = np.full((height, width), nodata, dtype=dtype)
    reproject(source, destination, src_transform=source_transform, src_crs=source_crs,
              src_nodata=nodata, dst_transform=destination_profile["transform"],
              dst_crs=destination_profile["crs"], dst_nodata=nodata, resampling=resampling)
    valid_out = np.zeros((height, width), dtype=np.uint8)
    reproject(np.asarray(valid, dtype=np.uint8), valid_out,
              src_transform=source_transform, src_crs=source_crs,
              dst_transform=destination_profile["transform"], dst_crs=destination_profile["crs"],
              resampling=Resampling.nearest)
    return destination, valid_out.astype(bool)


def _write(path, array, profile, nodata):
    output_profile = profile.copy()
    output_profile.update(driver="GTiff", count=1, dtype=array.dtype, nodata=nodata,
                          compress="deflate", tiled=False)
    with rasterio.open(path, "w", **output_profile) as dataset:
        dataset.write(array, 1)


def _write_hotspots_geojson(path, mask, transform, crs):
    transformer = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    features = []
    for geometry, value in shapes(mask.astype(np.uint8), mask=(mask == 1),
                                  transform=transform, connectivity=4):
        if int(value) != 1:
            continue
        wgs84_geometry = geom_transform(lambda x, y, z=None: transformer.transform(x, y),
                                        shape(geometry))
        features.append({"type": "Feature", "properties": {"class": "relative_hotspot"},
                         "geometry": mapping(wgs84_geometry)})
    document = {"type": "FeatureCollection", "name": "relative_hotspots",
                "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
                "features": features}
    path.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n")


def _vegetation_on_temperature_grid(temp_shape, temperature_profile):
    red, red_mask, _, red_transform, red_crs, red_nodata = _load(VEG / "red.tif")
    nir, nir_mask, _, nir_transform, nir_crs, nir_nodata = _load(VEG / "nir.tif")
    scl, scl_mask, _, scl_transform, scl_crs, scl_nodata = _load(VEG / "scl.tif")
    red_grid, red_grid_valid = _warp(red, red_mask, red_transform, red_crs,
                                     temperature_profile, Resampling.average, red_nodata or 0)
    nir_grid, nir_grid_valid = _warp(nir, nir_mask, nir_transform, nir_crs,
                                     temperature_profile, Resampling.average, nir_nodata or 0)
    scl_grid, scl_grid_valid = _warp(scl, scl_mask, scl_transform, scl_crs,
                                     temperature_profile, Resampling.nearest,
                                     int(scl_nodata or 0))
    # Sentinel-2 SCL 4=vegetation and 5=bare soil. Class 6 is water; cloud,
    # shadow, snow, unclassified and no-data classes are excluded.
    valid = red_grid_valid & nir_grid_valid & scl_grid_valid & np.isin(scl_grid, [4, 5])
    vegetation, vegetation_valid = ndvi(red_grid, nir_grid, valid)
    return vegetation, vegetation_valid, {"scene_id": S2_SCENE, "observation_date": "2025-03-12",
        "date_difference_days": 3, "source_resolution_m": {"red": 10, "nir": 10, "scl": 20},
        "analysis_grid_resolution_m": 30,
        "aggregation": "red/NIR stored reflectance DN averaged to thermal grid; SCL nearest-neighbour",
        "reflectance_scale": REFLECTANCE_SCALE, "reflectance_offset": REFLECTANCE_OFFSET,
        "reflectance_conversion_applied_once": True, "accepted_scl_classes": [4, 5],
        "water_excluded_by_scl_class": 6, "valid_pixels": int(vegetation_valid.sum()),
        "ndvi": _stats(vegetation[vegetation_valid])}


def analyze():
    started = time.monotonic()
    temp_k, temp_mask, profile, transform, crs, nodata = _load(RAS / "surface-temperature-k.tif")
    qa, qa_mask, qa_profile, qa_transform, qa_crs, _ = _load(RAS / "qa-pixel.tif")
    if temp_k.shape != qa.shape or profile["crs"] != qa_profile["crs"] or transform != qa_transform:
        raise ValueError("Landsat temperature and QA rasters are not aligned")
    valid = temp_mask & qa_mask & qa_valid(qa, qa_mask) & np.isfinite(temp_k)
    if nodata is not None:
        valid &= temp_k != nodata
    if not valid.any():
        raise ValueError("no valid surface-temperature observations")
    celsius = kelvin_to_celsius(temp_k, valid)
    land_mask = land_valid(qa, valid)
    # Statistics describe all valid LST pixels; relative hotspot threshold uses
    # land-only pixels when the Landsat QA water bit is available.
    hot = classify_hotspots(celsius, land_mask)
    vegetation = vegetation_valid = veg_meta = None
    if all((VEG / f"{name}.tif").exists() for name in ("red", "nir", "scl")):
        vegetation, vegetation_valid, veg_meta = _vegetation_on_temperature_grid(
            temp_k.shape, profile)
        common_land = land_mask & vegetation_valid
        if common_land.any():
            hot = classify_hotspots(celsius, common_land, vegetation)

    OUT.mkdir(parents=True, exist_ok=True)
    temp_output = np.where(valid, celsius, -9999).astype(np.float32)
    _write(OUT / "temperature-celsius.tif", temp_output,
           {**profile, "dtype": "float32", "nodata": -9999}, -9999)
    hotspot_output = np.where(land_mask, hot["hot_mask"].astype(np.uint8), 255).astype(np.uint8)
    _write(OUT / "hotspot-mask.tif", hotspot_output,
           {**profile, "dtype": "uint8", "nodata": 255}, 255)
    area_per_pixel = abs(transform.a * transform.e - transform.b * transform.d)
    vegetation_summary = None
    if vegetation is not None and vegetation_valid.any():
        ndvi_output = np.where(vegetation_valid, vegetation, -9999).astype(np.float32)
        _write(OUT / "ndvi-on-thermal-grid.tif", ndvi_output,
               {**profile, "dtype": "float32", "nodata": -9999}, -9999)
        common = hot["common_valid_mask"]
        overlap = hot["hot_low_vegetation_mask"]
        overlap_output = np.where(common, overlap.astype(np.uint8), 255).astype(np.uint8)
        _write(OUT / "hot-low-vegetation-mask.tif", overlap_output,
               {**profile, "dtype": "uint8", "nodata": 255}, 255)
        vegetation_summary = {**veg_meta, "common_valid_land_pixels": int(common.sum()),
            "low_vegetation_threshold_ndvi": hot["vegetation_threshold_ndvi"],
            "hot_low_vegetation_pixels": int(overlap.sum()),
            "hot_low_vegetation_area_m2": int(overlap.sum()) * area_per_pixel,
            "temperature_threshold_c": hot["temperature_threshold_c"]}

    _write_hotspots_geojson(OUT / "hotspots.geojson", hot["hot_mask"], transform, crs)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3 if vegetation is not None else 2, figsize=(13, 4))
    axes = np.atleast_1d(axes)
    axes[0].imshow(np.ma.masked_where(~valid, celsius), cmap="inferno")
    axes[0].set_title("Landsat surface temperature (°C)")
    axes[1].imshow(np.ma.masked_where(hotspot_output == 255, hotspot_output),
                   cmap="coolwarm", vmin=0, vmax=1)
    axes[1].set_title("Relative land hotspot (P90)")
    if vegetation is not None:
        axes[2].imshow(np.ma.masked_where(~vegetation_valid, vegetation), cmap="YlGn",
                       vmin=-1, vmax=1)
        axes[2].set_title("Sentinel-2 NDVI on 30 m grid")
    for axis in axes:
        axis.set_axis_off()
    fig.tight_layout()
    fig.savefig(OUT / "heat-preview.png", dpi=140)
    plt.close(fig)

    cell_area = float(area_per_pixel)
    summary = {"status": "EXPLORATORY_ONLY", "surface_temperature_not_air_temperature": True,
        "scene_id": ST_SCENE, "date": "2025-03-09", "temperature_units": "Celsius",
        "temperature_conversion": "saved Kelvin raster minus 273.15; Landsat scale/offset not reapplied",
        "grid": {"width": int(temp_k.shape[1]), "height": int(temp_k.shape[0]),
                 "crs": str(crs), "resolution_m": [abs(transform.a), abs(transform.e)]},
        "valid_pixels": int(valid.sum()), "invalid_pixels": int(valid.size - valid.sum()),
        "valid_coverage_percent": 100 * float(valid.sum()) / valid.size,
        "temperature_statistics_c": _stats(celsius[valid]),
        "relative_hotspot_population": "valid land pixels excluding Landsat QA_PIXEL water flag",
        "hotspot_method": "relative >=90th percentile of valid land LST; exploratory, not health-risk classification",
        "hotspot_temperature_threshold_c": hot["temperature_threshold_c"],
        "hotspot_pixels": int(hot["hot_mask"].sum()),
        "hotspot_area_m2": int(hot["hot_mask"].sum()) * cell_area,
        "vegetation": vegetation_summary,
        "limitations": ["Relative hotspot threshold is not independently validated.",
            "LST is not air temperature or individual heat exposure.",
            "The Sentinel-2 observation is three days later and temporal variation may affect the overlay.",
            "10 m optical reflectance and 20 m SCL are aggregated to the 30 m thermal grid; no finer thermal resolution is implied.",
            "Low vegetation and relative heat overlap is descriptive and does not establish causation."],
        "execution_seconds": round(time.monotonic() - started, 3)}
    (OUT / "analysis.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    return summary


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2, allow_nan=False))
