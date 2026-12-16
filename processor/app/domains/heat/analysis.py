"""Exploratory Landsat surface-temperature and Sentinel-2 vegetation analysis."""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.features import geometry_mask, shapes
from rasterio.warp import reproject
from shapely.geometry import mapping, shape
from shapely.ops import transform as transform_geometry

ALGORITHM_ID = "civiclens.heat.lst-ndvi-overlap"
ALGORITHM_VERSION = "1.1.0"
LANDSAT_QA_EXCLUDE_BITS = sum(1 << bit for bit in range(6))
SENTINEL_LAND_CLASSES = (4, 5)


def kelvin_to_celsius(kelvin: np.ndarray, valid: np.ndarray | None = None) -> np.ndarray:
    """Convert an already scaled Kelvin raster once; do not reapply ST_B10 scale."""
    values = np.asarray(kelvin, dtype=np.float32)
    result = values - np.float32(273.15)
    return np.where(np.asarray(valid, dtype=bool), result, np.nan) if valid is not None else result


def landsat_qa_valid(qa: np.ndarray, read_mask: np.ndarray | None = None) -> np.ndarray:
    """Mask fill, dilated cloud, cirrus, cloud, cloud shadow and snow/ice bits."""
    values = np.asarray(qa, dtype=np.uint16)
    valid = (values & LANDSAT_QA_EXCLUDE_BITS) == 0
    if read_mask is not None:
        valid &= np.asarray(read_mask, dtype=bool)
    return valid


def land_population(qa: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Keep valid observations for thermal statistics, excluding QA water for hotspots."""
    return np.asarray(valid, dtype=bool) & ((np.asarray(qa, dtype=np.uint16) & (1 << 7)) == 0)


def calculate_ndvi(red_dn: np.ndarray, nir_dn: np.ndarray, valid: np.ndarray,
                   scale: float = 0.0001, offset: float = -0.1,
                   nir_scale: float | None = None, nir_offset: float | None = None) -> tuple[np.ndarray, np.ndarray]:
    ns = scale if nir_scale is None else nir_scale
    no = offset if nir_offset is None else nir_offset
    if not all(math.isfinite(x) for x in (scale, offset, ns, no)) or scale <= 0 or ns <= 0:
        raise ValueError("Invalid Sentinel reflectance calibration")
    red = np.asarray(red_dn, dtype=np.float64) * scale + offset
    nir = np.asarray(nir_dn, dtype=np.float64) * ns + no
    denominator = red + nir
    ok = (np.asarray(valid, dtype=bool) & np.isfinite(red) & np.isfinite(nir)
          & (red >= 0) & (nir >= 0) & (denominator > 1e-6))
    result = np.full(red.shape, np.nan, dtype=np.float32)
    result[ok] = (nir[ok] - red[ok]) / denominator[ok]
    return result, ok


def percentile_mask(values: np.ndarray, valid: np.ndarray, percentile: float,
                    *, high: bool) -> tuple[float, np.ndarray]:
    data = np.asarray(values, dtype=np.float32)
    valid_mask = np.asarray(valid, dtype=bool) & np.isfinite(data)
    if not valid_mask.any():
        raise ValueError("cannot calculate a relative threshold without valid observations")
    threshold = float(np.percentile(data[valid_mask], percentile))
    mask = valid_mask & ((data >= threshold) if high else (data <= threshold))
    return threshold, mask


def _statistics(values: np.ndarray, valid: np.ndarray) -> dict[str, float | int]:
    selected = np.asarray(values)[np.asarray(valid, dtype=bool)]
    selected = selected[np.isfinite(selected)]
    if selected.size == 0:
        raise ValueError("statistics require at least one valid observation")
    return {"minimum": float(np.min(selected)), "maximum": float(np.max(selected)),
            "mean": float(np.mean(selected)), "median": float(np.median(selected)),
            "p05": float(np.percentile(selected, 5)), "p95": float(np.percentile(selected, 95)),
            "valid_pixels": int(selected.size)}


def _read(path: str | Path):
    with rasterio.open(path) as ds:
        return ds.read(1), ds.read_masks(1) > 0, ds.profile.copy(), ds.transform, ds.crs, ds.nodata


def _aligned(source: np.ndarray, source_valid: np.ndarray, source_profile: dict[str, Any],
             reference_profile: dict[str, Any], *, method: Resampling, nodata: float,
             categorical: bool = False) -> tuple[np.ndarray, np.ndarray]:
    size = (reference_profile["height"], reference_profile["width"])
    if (source.shape == size and source_profile["crs"] == reference_profile["crs"]
            and source_profile["transform"] == reference_profile["transform"]):
        return source, np.asarray(source_valid, dtype=bool)
    target_dtype = source.dtype if categorical else np.float32
    destination = np.full(size, nodata, dtype=target_dtype)
    # Dataset masks can mark pixels invalid even when their stored value is not
    # the nodata sentinel. Exclude them from continuous resampling as well.
    prepared = np.where(source_valid, source, nodata).astype(target_dtype)
    reproject(source=prepared, destination=destination,
              src_transform=source_profile["transform"], src_crs=source_profile["crs"],
              src_nodata=nodata, dst_transform=reference_profile["transform"],
              dst_crs=reference_profile["crs"], dst_nodata=nodata, resampling=method)
    valid_out = np.zeros(size, dtype=np.uint8)
    reproject(source=np.asarray(source_valid, dtype=np.uint8), destination=valid_out,
              src_transform=source_profile["transform"], src_crs=source_profile["crs"],
              dst_transform=reference_profile["transform"], dst_crs=reference_profile["crs"],
              resampling=Resampling.nearest if categorical else Resampling.min)
    return destination, valid_out.astype(bool)


def _write_raster(path: Path, values: np.ndarray, profile: dict[str, Any], *,
                  dtype: str, nodata: int | float, tags: dict[str, str] | None = None) -> None:
    target = profile.copy()
    target.update(driver="GTiff", count=1, dtype=dtype, nodata=nodata,
                  compress="deflate", tiled=False)
    with rasterio.open(path, "w", **target) as dst:
        dst.write(np.asarray(values, dtype=dtype), 1)
        if tags:
            dst.update_tags(**tags)


def _feature_collection(mask: np.ndarray, transform, crs, category: str) -> dict[str, Any]:
    transformer = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    features = []
    for geometry, value in shapes(mask.astype(np.uint8), mask=np.asarray(mask, dtype=bool),
                                  transform=transform, connectivity=4):
        if int(value) != 1:
            continue
        geom = transform_geometry(lambda x, y, z=None: transformer.transform(x, y), shape(geometry))
        features.append({"type": "Feature", "properties": {"class": category,
                         "status": "exploratory"}, "geometry": mapping(geom)})
    return {"type": "FeatureCollection", "name": category,
            "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
            "features": features}


def _write_geojson(path: Path, document: dict[str, Any]) -> None:
    path.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n")


def _color_overlay(values: np.ndarray, valid: np.ndarray, palette: str,
                   low: float | None = None, high: float | None = None) -> Image.Image:
    values = np.asarray(values, dtype=np.float32)
    valid = np.asarray(valid, dtype=bool) & np.isfinite(values)
    rgba = np.zeros((*values.shape, 4), dtype=np.uint8)
    if valid.any():
        lo = float(np.percentile(values[valid], 2)) if low is None else low
        hi = float(np.percentile(values[valid], 98)) if high is None else high
        scaled = np.zeros(values.shape, dtype=np.float32)
        scaled[valid] = np.clip((values[valid] - lo) / max(hi - lo, 1e-6), 0, 1)
        if palette == "temperature":
            stops = np.array([[28, 18, 68], [130, 42, 111], [225, 81, 45], [255, 220, 112]], dtype=np.float32)
        else:
            stops = np.array([[165, 52, 38], [230, 214, 127], [50, 139, 83], [5, 73, 55]], dtype=np.float32)
        points = scaled[valid] * (len(stops) - 1)
        left = np.floor(points).astype(int)
        right = np.minimum(left + 1, len(stops) - 1)
        fraction = (points - left)[:, None]
        rgba[valid, :3] = (stops[left] * (1 - fraction) + stops[right] * fraction).astype(np.uint8)
        rgba[valid, 3] = 220
    return Image.fromarray(rgba)


def _categorical_overlay(mask: np.ndarray, valid: np.ndarray, *, hot_color=(228, 64, 95)) -> Image.Image:
    mask = np.asarray(mask, dtype=bool)
    valid = np.asarray(valid, dtype=bool)
    rgba = np.zeros((*mask.shape, 4), dtype=np.uint8)
    rgba[valid & ~mask] = (49, 67, 79, 125)
    rgba[valid & mask] = (*hot_color, 230)
    return Image.fromarray(rgba)


def _write_preview(path: Path, temperature: np.ndarray, temp_valid: np.ndarray,
                   ndvi: np.ndarray, ndvi_valid: np.ndarray, hot: np.ndarray,
                   common: np.ndarray, overlap: np.ndarray, threshold_c: float,
                   threshold_ndvi: float | None) -> None:
    panels = [_color_overlay(temperature, temp_valid, "temperature"),
              _color_overlay(ndvi, ndvi_valid, "ndvi", -1, 1),
              _categorical_overlay(hot, temp_valid),
              _categorical_overlay(overlap, common, hot_color=(250, 179, 56))]
    labels = ["Landsat surface temperature (°C)", "Sentinel-2 NDVI on 30 m grid",
              "Relative land hotspot (P90)", "Hot + low vegetation (P25)"]
    width = max(p.width for p in panels)
    title_height, margin = 30, 12
    canvas = Image.new("RGB", (margin + (width + margin) * len(panels),
                                panels[0].height + title_height + 2 * margin), "#15212b")
    draw = ImageDraw.Draw(canvas)
    for i, (panel, label) in enumerate(zip(panels, labels)):
        x = margin + i * (width + margin)
        draw.text((x, margin), label, fill="#f2f6f8")
        canvas.paste(panel, (x, title_height + margin), panel)
    draw.text((margin, canvas.height - margin - 10),
              f"Exploratory · P90 {threshold_c:.2f} °C · NDVI P25 {threshold_ndvi if threshold_ndvi is not None else 'n/a'}",
              fill="#b4c3cf")
    canvas.save(path, format="PNG", optimize=True)


def analyze_rasters(*, temperature_path: str | Path, uncertainty_path: str | Path,
                    qa_path: str | Path, red_path: str | Path, nir_path: str | Path,
                    scl_path: str | Path, output_dir: str | Path,
                    thermal_metadata: dict[str, Any], vegetation_metadata: dict[str, Any],
                    aoi_geojson: dict[str, Any], temperature_percentile: float = 90,
                    vegetation_percentile: float = 25, max_uncertainty_k: float = 3.0,
                    max_temporal_offset_days: int = 5) -> dict[str, Any]:
    started = time.monotonic()
    aoi = shape(aoi_geojson)
    if aoi.is_empty or not aoi.is_valid or aoi.geom_type not in ("Polygon", "MultiPolygon"):
        raise ValueError("AOI must be a valid WGS84 Polygon or MultiPolygon")
    if not all(math.isfinite(float(value)) for value in aoi.bounds) or not (-180 <= aoi.bounds[0] <= aoi.bounds[2] <= 180) or not (-90 <= aoi.bounds[1] <= aoi.bounds[3] <= 90):
        raise ValueError("AOI coordinates must be finite WGS84 longitude/latitude")
    if not (0 < temperature_percentile < 100 and 0 < vegetation_percentile < 100):
        raise ValueError("percentiles must be between zero and one hundred")
    if max_uncertainty_k <= 0 or max_temporal_offset_days < 0:
        raise ValueError("uncertainty and temporal limits must be nonnegative")

    temp_k, temp_read, profile, transform, crs, temp_nodata = _read(temperature_path)
    uncertainty, uncertainty_read, unc_profile, unc_transform, unc_crs, unc_nodata = _read(uncertainty_path)
    qa, qa_read, qa_profile, qa_transform, qa_crs, qa_nodata = _read(qa_path)
    for name, arr, prof, tr, source_crs in (("uncertainty", uncertainty, unc_profile, unc_transform, unc_crs),
                                             ("QA_PIXEL", qa, qa_profile, qa_transform, qa_crs)):
        if arr.shape != temp_k.shape or prof["crs"] != profile["crs"] or tr != transform or source_crs != crs:
            raise ValueError(f"Landsat temperature and {name} rasters are not aligned")
    projected_aoi = transform_geometry(Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform, aoi)
    inside_aoi = geometry_mask([mapping(projected_aoi)], out_shape=temp_k.shape,
                               transform=transform, invert=True, all_touched=False)
    uncertainty_valid = (uncertainty_read & np.isfinite(uncertainty)
                         & ((uncertainty != unc_nodata) if unc_nodata is not None else True)
                         & (uncertainty >= 0) & (uncertainty <= max_uncertainty_k))
    qa_valid = landsat_qa_valid(qa, qa_read)
    temperature_valid = (inside_aoi & temp_read & qa_valid & uncertainty_valid
                         & np.isfinite(temp_k)
                         & ((temp_k != temp_nodata) if temp_nodata is not None else True))
    if not temperature_valid.any():
        raise ValueError("no valid temperature pixels remain after AOI, QA and uncertainty masks")
    temp_c = kelvin_to_celsius(temp_k, temperature_valid)
    land_valid_mask = land_population(qa, temperature_valid)
    threshold_c, hotspot = percentile_mask(temp_c, land_valid_mask,
                                            temperature_percentile, high=True)

    red, red_valid, red_profile, _, _, red_nodata = _read(red_path)
    nir, nir_valid, nir_profile, _, _, nir_nodata = _read(nir_path)
    scl, scl_valid, scl_profile, _, _, scl_nodata = _read(scl_path)
    if red.shape != nir.shape or red_profile["crs"] != nir_profile["crs"] or red_profile["transform"] != nir_profile["transform"]:
        raise ValueError("Sentinel-2 red and NIR inputs are not aligned")
    red_grid, red_grid_valid = _aligned(red, red_valid, red_profile, profile,
                                        method=Resampling.average, nodata=float(red_nodata or 0))
    nir_grid, nir_grid_valid = _aligned(nir, nir_valid, nir_profile, profile,
                                        method=Resampling.average, nodata=float(nir_nodata or 0))
    scl_grid, scl_grid_valid = _aligned(scl, scl_valid, scl_profile, profile,
                                        method=Resampling.nearest, nodata=int(scl_nodata or 0), categorical=True)
    optical_valid = (inside_aoi & red_grid_valid & nir_grid_valid & scl_grid_valid
                     & np.isin(scl_grid, SENTINEL_LAND_CLASSES))
    try:
        red_cal = vegetation_metadata["assets"]["red"]
        nir_cal = vegetation_metadata["assets"]["nir"]
        red_scale, red_offset = float(red_cal["scale"]), float(red_cal["offset"])
        nir_scale, nir_offset = float(nir_cal["scale"]), float(nir_cal["offset"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Sentinel reflectance calibration metadata is required") from None
    ndvi, ndvi_valid = calculate_ndvi(red_grid, nir_grid, optical_valid, red_scale, red_offset,
                                      nir_scale, nir_offset)

    from datetime import date
    thermal_date = str(thermal_metadata["observation_datetime"])[:10]
    vegetation_date = str(vegetation_metadata["observation_datetime"])[:10]
    date_difference_days = abs((date.fromisoformat(thermal_date) - date.fromisoformat(vegetation_date)).days)
    temporal_compatible = date_difference_days <= max_temporal_offset_days
    common = land_valid_mask & ndvi_valid if temporal_compatible else np.zeros(temp_k.shape, dtype=bool)
    threshold_ndvi = None
    overlap = np.zeros(temp_k.shape, dtype=bool)
    if common.any():
        threshold_ndvi, low_vegetation = percentile_mask(ndvi, common, vegetation_percentile, high=False)
        overlap = common & hotspot & low_vegetation

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    nodata_float = -9999.0
    _write_raster(out / "temperature-celsius.tif", np.where(temperature_valid, temp_c, nodata_float),
                  profile, dtype="float32", nodata=nodata_float,
                  tags={"units": "degree_Celsius", "conversion": "scaled Kelvin minus 273.15; no second ST_B10 scale"})
    _write_raster(out / "temperature-uncertainty-k.tif", np.where(uncertainty_read & inside_aoi, uncertainty, nodata_float),
                  profile, dtype="float32", nodata=nodata_float, tags={"units": "K", "source": "Landsat ST_QA"})
    _write_raster(out / "ndvi.tif", np.where(ndvi_valid, ndvi, nodata_float), profile,
                  dtype="float32", nodata=nodata_float,
                  tags={"units": "unitless", "scale": "0.0001", "offset": "-0.1", "conversion_applied_once": "true"})
    hotspot_values = np.where(land_valid_mask, hotspot.astype(np.uint8), 255).astype(np.uint8)
    _write_raster(out / "hotspot-mask.tif", hotspot_values, profile, dtype="uint8", nodata=255,
                  tags={"class_0": "valid non-hot", "class_1": "relative hotspot", "class_255": "unknown"})
    overlap_values = np.where(common, overlap.astype(np.uint8), 255).astype(np.uint8)
    _write_raster(out / "hot-low-vegetation-mask.tif", overlap_values, profile, dtype="uint8", nodata=255,
                  tags={"class_0": "not overlap", "class_1": "relative hot and low NDVI", "class_255": "unknown"})
    quality_values = np.where(temperature_valid, 1, 0).astype(np.uint8)
    _write_raster(out / "quality-mask.tif", quality_values, profile, dtype="uint8", nodata=255,
                  tags={"class_1": "valid temperature", "class_0": "unknown or excluded"})

    hotspot_geojson = _feature_collection(hotspot, transform, crs, "relative_thermal_hotspot")
    overlap_geojson = _feature_collection(overlap, transform, crs, "relative_hot_low_vegetation_overlap")
    _write_geojson(out / "hotspots.geojson", hotspot_geojson)
    _write_geojson(out / "hot-low-vegetation.geojson", overlap_geojson)
    _color_overlay(temp_c, temperature_valid, "temperature").save(out / "temperature-overlay.png", optimize=True)
    _color_overlay(ndvi, ndvi_valid, "ndvi", -1, 1).save(out / "ndvi-overlay.png", optimize=True)
    _categorical_overlay(hotspot, land_valid_mask).save(out / "hotspot-overlay.png", optimize=True)
    _categorical_overlay(overlap, common, hot_color=(250, 179, 56)).save(out / "hot-low-vegetation-overlay.png", optimize=True)
    _write_preview(out / "heat-preview.png", temp_c, temperature_valid, ndvi, ndvi_valid,
                   hotspot, common, overlap, threshold_c, threshold_ndvi)

    pixel_area = abs(transform.a * transform.e - transform.b * transform.d)
    valid_count = int(temperature_valid.sum())
    inside_count = int(inside_aoi.sum())
    common_count = int(common.sum())
    ndvi_count = int(ndvi_valid.sum())
    stats_ndvi = _statistics(ndvi, ndvi_valid) if ndvi_count else None
    stability = []
    for percentile in sorted({max(0.001, temperature_percentile - 5), temperature_percentile,
                              min(99.999, temperature_percentile + 5)}):
        cut, candidate = percentile_mask(temp_c, land_valid_mask, percentile, high=True)
        union = int((candidate | hotspot).sum())
        stability.append({"percentile": percentile, "threshold_c": cut,
                          "pixels": int(candidate.sum()), "area_m2": float(candidate.sum() * pixel_area),
                          "jaccard_with_selected": float((candidate & hotspot).sum() / union) if union else None})
    bbox_wgs84 = list(aoi.bounds)
    summary = {
        "status": "EXPLORATORY_ONLY", "domain": "heat", "surface_temperature_not_air_temperature": True,
        "health_risk_validated": False, "algorithm_id": ALGORITHM_ID, "algorithm_version": ALGORITHM_VERSION,
        "aoi_bbox_epsg4326": bbox_wgs84, "aoi_geojson": aoi_geojson,
        "grid": {"width": int(temp_k.shape[1]), "height": int(temp_k.shape[0]), "crs": str(crs),
                 "resolution_m": [abs(transform.a), abs(transform.e)], "pixel_area_m2": float(pixel_area)},
        "landsat": {"scene_id": thermal_metadata.get("scene_id"), "provider": thermal_metadata.get("provider"),
                    "collection": thermal_metadata.get("collection"), "observation_datetime": thermal_metadata.get("observation_datetime"),
                    "license": thermal_metadata.get("license", "USGS Landsat Collection 2 public-domain data"),
                    "attribution": thermal_metadata.get("attribution", "USGS Landsat Collection 2 Level-2"),
                    "temperature_statistics_c": _statistics(temp_c, temperature_valid),
                    "uncertainty_statistics_k": _statistics(uncertainty, uncertainty_read & inside_aoi & np.isfinite(uncertainty)),
                    "quality": {"aoi_pixels": inside_count, "valid_pixels": valid_count,
                                "unknown_or_excluded_pixels": inside_count - valid_count,
                                "coverage_percent": 100.0 * valid_count / inside_count if inside_count else 0.0,
                                "uncertainty_limit_k": max_uncertainty_k,
                                "qa_excluded_bits": [0, 1, 2, 3, 4, 5],
                                "water_flag_excluded_from_hotspot_population": True}},
        "sentinel2": {"scene_id": vegetation_metadata.get("scene_id"),
                      "observation_datetime": vegetation_metadata.get("observation_datetime"),
                      "provider": vegetation_metadata.get("provider", "Element 84 Earth Search"),
                      "license": vegetation_metadata.get("license", "Copernicus Sentinel-2 terms; confirm collection-specific conditions"),
                      "attribution": vegetation_metadata.get("attribution", "Copernicus Sentinel-2 L2A"),
                      "date_difference_days": date_difference_days,
                      "maximum_temporal_offset_days": max_temporal_offset_days,
                      "temporally_compatible": temporal_compatible,
                      "reflectance_scale": red_scale, "reflectance_offset": red_offset,
                      "nir_reflectance_scale": nir_scale, "nir_reflectance_offset": nir_offset,
                      "reflectance_conversion_applied_once": True,
                      "accepted_scl_classes": list(SENTINEL_LAND_CLASSES), "water_scl_class_excluded": 6,
                      "source_resolution_m": {"red": 10, "nir": 10, "scl": 20},
                      "analysis_grid_m": [abs(transform.a), abs(transform.e)],
                      "ndvi_statistics": stats_ndvi, "valid_ndvi_pixels": ndvi_count,
                      "common_valid_pixels": common_count,
                      "common_valid_coverage_percent": 100.0 * common_count / inside_count if inside_count else 0.0,
                      "low_vegetation_threshold": threshold_ndvi},
        "relative_hotspot": {"percentile": temperature_percentile, "threshold_c": threshold_c,
                             "population": "QA-valid land pixels; Landsat water flag excluded",
                             "pixels": int(hotspot.sum()), "area_m2": float(hotspot.sum() * pixel_area),
                             "area_km2": float(hotspot.sum() * pixel_area / 1_000_000)},
        "hot_low_vegetation_overlap": {"status": "ASSESSED" if common_count else ("NOT_ASSESSED_TEMPORALLY_INCOMPATIBLE" if not temporal_compatible else "NO_COMMON_VALID_PIXELS"),
                                       "pixels": int(overlap.sum()), "area_m2": float(overlap.sum() * pixel_area),
                                       "area_km2": float(overlap.sum() * pixel_area / 1_000_000),
                                       "descriptive_only": True},
        "diagnostics": {"land_valid_pixels": int(land_valid_mask.sum()),
                        "thermal_valid_pixels": valid_count, "aoi_pixels": inside_count,
                        "vegetation_valid_pixels": ndvi_count, "common_land_pixels": common_count,
                        "vegetation_fraction_of_thermal_land": float(common_count / land_valid_mask.sum()) if land_valid_mask.any() else None,
                        "hotspot_threshold_sensitivity": stability,
                        "historical_comparison": "NOT_EXECUTED_SINGLE_THERMAL_OBSERVATION",
                        "quality_scope": "QA_PIXEL bits 0–5 and ST_QA uncertainty; no separate radiometric saturation layer supplied"},
        "resampling": {"red_nir": "average to Landsat thermal grid", "scl": "nearest-neighbour",
                       "analysis_resolution_claim": "30 m Landsat analysis grid; optical data aggregated; no finer thermal detail implied"},
        "limitations": ["EXPLORATORY_ONLY; relative thresholds are not accuracy validated.",
                        "Land-surface temperature is not air temperature or personal heat exposure.",
                        "Thermal/optical temporal differences are recorded; the overlap is descriptive and not causal.",
                        "No independent heat-risk or health-outcome validation was performed."],
        "execution_seconds": round(time.monotonic() - started, 3),
    }
    (out / "analysis.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    return summary
