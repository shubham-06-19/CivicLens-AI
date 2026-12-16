"""Create auditable atmospheric artifacts from one or two actual AOT granules."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from .aot import AotGranule, aggregate_projected, compare_grids, comparison_support, valid_aot_mask

MMR_BOUNDS = (72.35, 18.45, 73.55, 19.55)
GRID_SIZE_M = 5000
QA_THRESHOLD = 0.5


def summarize(granule: AotGranule, bounds: tuple[float, float, float, float] = MMR_BOUNDS,
              aoi_geometry: dict | None = None) -> dict[str, Any]:
    west, south, east, north = bounds
    in_aoi = (np.isfinite(granule.longitude) & np.isfinite(granule.latitude)
              & (granule.longitude >= west) & (granule.longitude <= east)
              & (granule.latitude >= south) & (granule.latitude <= north))
    if aoi_geometry is not None:
        from shapely.geometry import shape
        from shapely import contains_xy
        in_aoi &= contains_xy(shape(aoi_geometry), granule.longitude, granule.latitude)
    valid = valid_aot_mask(granule.aot, granule.qa, granule.longitude, granule.latitude,
                           QA_THRESHOLD, granule.processing_flags)
    if aoi_geometry is not None:
        from shapely.geometry import shape
        from shapely import contains_xy
        valid &= contains_xy(shape(aoi_geometry), granule.longitude, granule.latitude)
    grid = aggregate_projected(granule.longitude, granule.latitude, granule.aot, valid, bounds, GRID_SIZE_M)
    valid_grid = np.isfinite(grid["values"])
    values = grid["values"][valid_grid].astype(float)
    valid_aoi = valid & in_aoi
    precision_valid = valid_aoi & np.isfinite(granule.precision) & (granule.precision >= 0)
    precision = granule.precision[precision_valid].astype(float)
    source = granule.aot[valid_aoi].astype(float)
    grid_statistics = {
        "unit": granule.units, "minimum": float(values.min()) if values.size else None,
        "maximum": float(values.max()) if values.size else None,
        "mean": float(values.mean()) if values.size else None,
        "median": float(np.median(values)) if values.size else None,
        "p95": float(np.percentile(values, 95)) if values.size else None,
        "valid_grid_cells": int(values.size),
        "total_grid_cells": int(grid["width"] * grid["height"]),
        "coverage_fraction": float(values.size / (grid["width"] * grid["height"])),
        "valid_source_pixels": int(valid_aoi.sum()),
        "aoi_source_pixels": int(in_aoi.sum()),
        "valid_source_coverage_fraction": float(valid_aoi.sum() / in_aoi.sum()) if in_aoi.any() else 0.0,
        "median_product_precision": float(np.median(precision)) if precision.size else None,
        "precision_unit": granule.units}
    source_stats = {"unit": granule.units, "count": int(source.size),
                    "minimum": float(source.min()) if source.size else None,
                    "maximum": float(source.max()) if source.size else None,
                    "mean": float(source.mean()) if source.size else None,
                    "median": float(np.median(source)) if source.size else None,
                    "p95": float(np.percentile(source, 95)) if source.size else None}
    return {"grid": grid, "valid_grid": valid_grid, "statistics": grid_statistics,
            "source_pixel_statistics": source_stats, "valid_source_mask": valid}


def hotspot_mask(values: np.ndarray, valid: np.ndarray) -> tuple[np.ndarray, float | None]:
    """Experimental relative top-quartile AOT cells; not a health-risk classifier."""
    values, valid = np.asarray(values), np.asarray(valid, dtype=bool)
    if values.shape != valid.shape:
        raise ValueError("values and validity mask must share a grid")
    chosen = valid & np.isfinite(values)
    result = np.zeros(values.shape, dtype=bool)
    if not chosen.any():
        return result, None
    threshold = float(np.quantile(values[chosen], 0.75))
    result[chosen] = values[chosen] >= threshold
    return result, threshold


def write_outputs(granule: AotGranule, result: dict[str, Any], output: Path,
                  baseline: AotGranule | None = None,
                  baseline_result: dict[str, Any] | None = None,
                  bounds: tuple[float, float, float, float] = MMR_BOUNDS,
                  aoi_geometry: dict | None = None) -> dict[str, Any]:
    import rasterio
    from PIL import Image
    from pyproj import Transformer
    from rasterio.transform import from_origin

    output.mkdir(parents=True, exist_ok=True)
    grid = result["grid"]
    values = grid["values"]
    transform = from_origin(grid["left"], grid["top"], GRID_SIZE_M, GRID_SIZE_M)
    nodata = -9999.0
    safe = np.where(np.isfinite(values), values, nodata).astype(np.float32)
    raster_path = output / "aot-494nm.tif"
    with rasterio.open(raster_path, "w", driver="GTiff", height=grid["height"], width=grid["width"],
                       count=1, dtype="float32", crs=grid["crs"], transform=transform,
                       nodata=nodata, compress="deflate") as dst:
        dst.write(safe, 1)
        dst.update_tags(measurement="aerosol optical thickness", wavelength_nm="494",
                        units=granule.units, source_resolution="TROPOMI native pixel footprint; grid is 5000 m aggregation")

    hot, threshold = hotspot_mask(values, result["valid_grid"])
    mask_path = output / "relative-aerosol-hotspots.tif"
    mask_out = np.where(result["valid_grid"], hot.astype(np.uint8), 255).astype(np.uint8)
    with rasterio.open(mask_path, "w", driver="GTiff", height=grid["height"], width=grid["width"],
                       count=1, dtype="uint8", crs=grid["crs"], transform=transform,
                       nodata=255, compress="deflate") as dst:
        dst.write(mask_out, 1)
        dst.update_tags(classification="relative top quartile among valid AOT grid cells", threshold=str(threshold))

    # GeoJSON cell boundaries are transformed to WGS84; point observations are not interpolated.
    to_wgs84 = Transformer.from_crs(grid["crs"], "EPSG:4326", always_xy=True)
    features = []
    for row, col in zip(*np.where(hot)):
        x0 = grid["left"] + int(col) * GRID_SIZE_M
        y1 = grid["top"] - int(row) * GRID_SIZE_M
        ring_xy = [(x0, y1), (x0 + GRID_SIZE_M, y1), (x0 + GRID_SIZE_M, y1 - GRID_SIZE_M),
                   (x0, y1 - GRID_SIZE_M), (x0, y1)]
        ring = [list(to_wgs84.transform(x, y)) for x, y in ring_xy]
        cell_geometry = {"type": "Polygon", "coordinates": [ring]}
        if aoi_geometry is not None:
            from shapely.geometry import mapping, shape
            from shapely.validation import make_valid
            intersection = make_valid(shape(cell_geometry)).intersection(make_valid(shape(aoi_geometry)))
            if intersection.is_empty:
                continue
            cell_geometry = mapping(intersection)
        features.append({"type": "Feature", "geometry": cell_geometry,
                         "properties": {"aot_494nm": float(values[row, col]), "relative_threshold": threshold,
                                        "status": "exploratory", "source_scene": granule.scene_id}})
    geojson_path = output / "relative-aerosol-hotspots.geojson"
    geojson_path.write_text(json.dumps({"type": "FeatureCollection", "features": features}, allow_nan=False))

    finite = values[np.isfinite(values)]
    if finite.size:
        lo, hi = np.percentile(finite, [2, 98])
        scale = max(float(hi - lo), 1e-12)
        norm = np.clip((np.nan_to_num(values, nan=lo) - lo) / scale, 0, 1)
        rgb = np.stack([norm, np.clip(1 - abs(norm - 0.5) * 2, 0, 1), 1 - norm], axis=-1)
        pixels = (rgb * 255).astype(np.uint8)
        pixels[~result["valid_grid"]] = [96, 101, 110]
    else:
        pixels = np.full((*values.shape, 3), 96, dtype=np.uint8)
    preview = output / "aot-preview.png"
    Image.fromarray(pixels, "RGB").resize((grid["width"] * 4, grid["height"] * 4), Image.Resampling.NEAREST).save(preview)

    analysis: dict[str, Any] = {"domain": "atmosphere", "product": "S5P-PAL L2 AER_OT",
        "source_provider": "S5P-PAL", "source_attribution": "Modified Copernicus Sentinel data; AOT processor developed and maintained by KNMI",
        "source_license_status": "S5P-PAL portal displays all rights reserved; derivative redistribution terms unresolved",
        "scene_id": granule.scene_id, "observation_time_utc": granule.observed_at,
        "measurement": "aerosol optical thickness", "wavelength_nm": granule.wavelength_nm,
        "units": granule.units,
        "quality_rule": ("qa_value > 0.5 and finite geolocation/value when populated; "
                         "otherwise processing_quality_flags == 0 and finite geolocation/value"),
        "qa_value_available_pixels": int(np.isfinite(granule.qa).sum()),
        "processing_flag_success_pixels": int(np.sum(granule.processing_flags == 0)) if granule.processing_flags is not None else None,
        "grid_crs": grid["crs"], "grid_resolution_m": GRID_SIZE_M,
        "native_resolution_note": "TROPOMI source footprints are kilometre-scale; 5 km cells aggregate source pixel centres and do not imply finer native resolution.",
        "aoi_bbox_wgs84": list(bounds), "aoi_geometry_masked": aoi_geometry is not None,
        "statistics": result["statistics"], "source_pixel_statistics": result["source_pixel_statistics"],
        "relative_hotspot": {"method": "top quartile of valid regional grid-cell means", "threshold": threshold,
                             "cells": int(hot.sum()), "status": "exploratory"},
        "uncertainty": {"median_product_precision": result["statistics"]["median_product_precision"],
                        "coverage_fraction": result["statistics"]["coverage_fraction"]},
        "scientific_limitations": ["AOT is a dimensionless atmospheric aerosol column retrieval, not NO2/SO2/CO/O3 concentration, surface PM, AQI, or street-level exposure.",
                                   "Natural and anthropogenic aerosol sources are not separated by this regional summary.",
                                   "Relative hotspots are exploratory and have no independent local validation.",
                                   "S5P-PAL portal terms say all rights reserved; redistribution terms require owner/legal review."]}
    if baseline is not None and baseline_result is not None:
        baseline_grid = baseline_result["grid"]
        if any(baseline_grid[k] != grid[k] for k in ("crs", "left", "top", "width", "height", "cell_size_m")):
            raise ValueError("AOT comparison requires an identical projected grid")
        if baseline.units != granule.units or baseline.wavelength_nm != granule.wavelength_nm:
            raise ValueError("AOT comparison requires matching units and wavelength")
        comparison = compare_grids(baseline_result["grid"]["values"], values)
        support = comparison_support(comparison["comparable_cells"], values.size)
        change_path = output / "aot-change.tif"
        change_safe = np.where(comparison["common_mask"], comparison["change"], nodata).astype(np.float32)
        with rasterio.open(change_path, "w", driver="GTiff", height=grid["height"], width=grid["width"],
                           count=1, dtype="float32", crs=grid["crs"], transform=transform,
                           nodata=nodata, compress="deflate") as dst:
            dst.write(change_safe, 1)
            dst.update_tags(measurement="difference in aerosol optical thickness", baseline_scene=baseline.scene_id,
                            event_scene=granule.scene_id, comparison_support=support["status"],
                            trend_claim_permitted="false")
        analysis["comparison"] = {"baseline_scene_id": baseline.scene_id,
            "baseline_observation_time_utc": baseline.observed_at,
            "comparable_cells": comparison["comparable_cells"],
            "common_grid_coverage_fraction": float(comparison["comparable_cells"] / (grid["width"] * grid["height"])),
            "days_between_observations": abs((date.fromisoformat(granule.observed_at[:10])
                                               - date.fromisoformat(baseline.observed_at[:10])).days),
            "support": support, "wavelength_nm": granule.wavelength_nm, "units": granule.units,
            "change_mean": comparison["change_mean"] if support["status"] == "DESCRIPTIVE_ONLY" else None,
            "change_median": comparison["change_median"] if support["status"] == "DESCRIPTIVE_ONLY" else None,
            "trend_claim_permitted": False,
            "same_product_and_wavelength": True, "common_finite_cell_mask": True,
            "limitations": "Regional AOT difference is descriptive; observation conditions, cloud/QA sampling, aerosols and retrieval uncertainty can differ. It is not a causal trend or surface pollution change."}
    summary_path = output / "analysis.json"
    summary_path.write_text(json.dumps(analysis, indent=2, allow_nan=False))
    return {"analysis": analysis, "files": [str(x) for x in [raster_path, mask_path, geojson_path, preview, summary_path]]}
