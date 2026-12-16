"""Exploratory Sentinel-2 NDWI analysis primitives and artifact generation."""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.enums import Resampling
from PIL import Image, ImageDraw
from rasterio.features import shapes
from rasterio.transform import Affine
from rasterio.warp import reproject
from rasterio.warp import transform_geom
from shapely.geometry import shape

BAD_SCL = {0, 1, 3, 7, 8, 9, 10, 11}
VALID_SCL = {2, 4, 5, 6}
THRESHOLDS = (-0.1, 0.0, 0.1, 0.2, 0.3)
UNKNOWN, NON_WATER, WATER = 255, 0, 1
STABLE_NON_WATER, STABLE_WATER, EXPANSION, DEPLETION = 0, 1, 2, 3


def reflectance(values: np.ndarray, scale: float, offset: float) -> np.ndarray:
    """Convert stored DN exactly once using STAC raster:bands scale/offset."""
    if not math.isfinite(scale) or scale <= 0 or not math.isfinite(offset):
        raise ValueError("reflectance scale and offset must be finite with positive scale")
    scaled = np.asarray(values, dtype=np.float64) * scale
    result = scaled + offset
    # Only cancellation at float64 arithmetic precision is treated as zero.
    error_bound = 4 * np.finfo(np.float64).eps * np.maximum(np.abs(scaled), abs(offset))
    return np.where(np.abs(result) <= error_bound, 0.0, result)


def calculate_ndwi(green: np.ndarray, nir: np.ndarray, valid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if green.shape != nir.shape or green.shape != valid.shape:
        raise ValueError("green, NIR, and validity arrays must have identical shapes")
    # Reflectance conversion handles arithmetic cancellation. Negative physical
    # reflectances remain unknown and are never clipped into the NDWI domain.
    denominator = green + nir
    # NDWI is bounded in [-1, 1] only for non-negative band reflectances.
    # Negative offset-corrected reflectance can make the denominator ill-conditioned
    # and produce finite values outside that physical range; those observations are unknown.
    # Use float32 epsilon because reflectance arrays and this sum are float32.
    valid = (valid.astype(bool) & np.isfinite(green) & np.isfinite(nir) & np.isfinite(denominator)
             & (green >= 0) & (nir >= 0) & (denominator > np.finfo(np.float32).eps))
    result = np.full(green.shape, np.nan, dtype=np.float32)
    np.divide(green - nir, denominator, out=result, where=valid)
    return result, valid


def make_valid_mask(green_mask: np.ndarray, nir_mask: np.ndarray, scl: np.ndarray,
                    scl_mask: np.ndarray, geometry_mask: np.ndarray | None = None) -> np.ndarray:
    if not (green_mask.shape == nir_mask.shape == scl.shape == scl_mask.shape):
        raise ValueError("input masks and SCL must share an aligned grid")
    valid = (green_mask > 0) & (nir_mask > 0) & (scl_mask > 0) & np.isin(scl, list(VALID_SCL))
    valid &= ~np.isin(scl, list(BAD_SCL))
    if geometry_mask is not None:
        if geometry_mask.shape != valid.shape:
            raise ValueError("AOI mask must match the raster grid")
        valid &= geometry_mask
    return valid


def segment(ndwi: np.ndarray, valid: np.ndarray, threshold: float = 0.0) -> np.ndarray:
    if ndwi.shape != valid.shape:
        raise ValueError("NDWI and validity arrays must share a shape")
    if not math.isfinite(threshold) or not -1 <= threshold <= 1:
        raise ValueError("NDWI threshold must be finite and within [-1, 1]")
    mask = np.full(ndwi.shape, UNKNOWN, dtype=np.uint8)
    mask[valid] = (ndwi[valid] > threshold).astype(np.uint8)
    return mask


def pixel_area(transform: Affine) -> float:
    return abs(transform.a * transform.e - transform.b * transform.d)


def classify_changes(older: np.ndarray, newer: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if older.shape != newer.shape:
        raise ValueError("aligned water masks must have identical shapes")
    common = (older != UNKNOWN) & (newer != UNKNOWN)
    change = np.full(older.shape, UNKNOWN, dtype=np.uint8)
    old_water, new_water = older == WATER, newer == WATER
    change[common & ~old_water & ~new_water] = STABLE_NON_WATER
    change[common & old_water & new_water] = STABLE_WATER
    change[common & ~old_water & new_water] = EXPANSION
    change[common & old_water & ~new_water] = DEPLETION
    return change, common


def align_categorical(source: np.ndarray, source_profile: dict[str, Any],
                      reference_profile: dict[str, Any]) -> np.ndarray:
    """Reproject tri-state masks with nearest-neighbour; unknown remains nodata."""
    destination = np.full((reference_profile["height"], reference_profile["width"]), UNKNOWN, dtype=np.uint8)
    reproject(source.astype(np.uint8), destination,
              src_transform=source_profile["transform"], src_crs=source_profile["crs"], src_nodata=UNKNOWN,
              dst_transform=reference_profile["transform"], dst_crs=reference_profile["crs"],
              dst_nodata=UNKNOWN, resampling=Resampling.nearest)
    return destination


def comparison_metrics(older: np.ndarray, newer: np.ndarray, transform: Affine) -> dict[str, Any]:
    change, common = classify_changes(older, newer)
    if not common.any():
        raise ValueError("observations have no common valid pixels")
    area = pixel_area(transform)
    count = lambda label: int(np.count_nonzero(change == label))
    earlier, later = int(np.count_nonzero((older == WATER) & common)), int(np.count_nonzero((newer == WATER) & common))
    expansion, depletion = count(EXPANSION), count(DEPLETION)
    earlier_area, later_area = earlier * area, later * area
    expansion_area, depletion_area = expansion * area, depletion * area
    net = later_area - earlier_area
    if not np.isclose(net, expansion_area - depletion_area, rtol=0.0, atol=1e-7):
        raise ArithmeticError("water area conservation identity failed")
    total = older.size
    return {"pixel_area_m2": area, "total_pixels": total, "comparable_pixels": int(common.sum()),
            "comparable_observation_area_m2": total * area, "common_valid_area_m2": int(common.sum()) * area,
            "common_valid_coverage_percent": float(common.sum() / total * 100),
            "earlier_water_pixels": earlier, "later_water_pixels": later,
            "earlier_water_area_m2": earlier_area, "later_water_area_m2": later_area,
            "stable_water_area_m2": count(STABLE_WATER) * area,
            "stable_non_water_area_m2": count(STABLE_NON_WATER) * area,
            "expansion_pixels": expansion, "depletion_pixels": depletion,
            "expansion_area_m2": expansion_area, "depletion_area_m2": depletion_area,
            "net_change_m2": net, "absolute_change_m2": abs(net),
            "percentage_change": net / earlier_area * 100 if earlier_area else None,
            "conservation_identity_valid": True}


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _raster_bytes(path: Path, array: np.ndarray, profile: dict[str, Any], dtype: str, nodata: Any) -> None:
    out_profile = dict(profile)
    out_profile.update(driver="GTiff", count=1, dtype=dtype, nodata=nodata, compress="deflate")
    with rasterio.open(path, "w", **out_profile) as dst:
        dst.write(array.astype(dtype), 1)


def polygon_collection(mask: np.ndarray, value: int, transform: Affine, crs: Any,
                       properties: dict[str, Any]) -> dict[str, Any]:
    features = []
    for geometry, _ in shapes(mask.astype(np.uint8), mask=mask == value, transform=transform):
        projected = shape(geometry)
        if projected.is_empty:
            continue
        features.append({"type": "Feature", "properties": properties,
                         "geometry": transform_geom(crs, "EPSG:4326", geometry)})
    return {"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": "EPSG:4326"}}, "features": features}


def analyze_arrays(green_dn: np.ndarray, nir_dn: np.ndarray, scl: np.ndarray,
                   green_mask: np.ndarray, nir_mask: np.ndarray, scl_mask: np.ndarray,
                   profile: dict[str, Any], green_scale: float, green_offset: float,
                   nir_scale: float, nir_offset: float, scene: dict[str, Any],
                   output_dir: str | Path, threshold: float = 0.0,
                   geometry_mask: np.ndarray | None = None) -> dict[str, Any]:
    started = time.monotonic()
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    if not (green_dn.shape == nir_dn.shape == scl.shape):
        raise ValueError("Green, NIR, and SCL arrays must be aligned before analysis")
    valid = make_valid_mask(green_mask, nir_mask, scl, scl_mask, geometry_mask)
    green = reflectance(green_dn, green_scale, green_offset)
    nir = reflectance(nir_dn, nir_scale, nir_offset)
    candidate_valid = valid.copy()
    epsilon = np.finfo(np.float64).eps
    roundoff_reflectance = candidate_valid & (((green < 0) & (green >= -epsilon)) | ((nir < 0) & (nir >= -epsilon)))
    negative_reflectance = candidate_valid & ((green < -epsilon) | (nir < -epsilon))
    denominator = green + nir
    near_zero_denominator = candidate_valid & (green >= 0) & (nir >= 0) & (denominator <= np.finfo(np.float32).eps)
    ndwi, valid = calculate_ndwi(green, nir, valid)
    mask = segment(ndwi, valid, threshold)
    area = pixel_area(profile["transform"])
    valid_count, water_count = int(valid.sum()), int(np.count_nonzero(mask == WATER))
    total = int(mask.size)
    sensitivity = {}
    for candidate in THRESHOLDS:
        count = int(np.count_nonzero(valid & (ndwi > candidate)))
        sensitivity[str(candidate)] = {"water_pixels": count, "water_area_m2": count * area,
                                       "water_area_km2": count * area / 1_000_000}
    valid_ndwi = ndwi[valid]
    ndwi_statistics = {"minimum": float(valid_ndwi.min()), "maximum": float(valid_ndwi.max()),
                        "mean": float(valid_ndwi.mean()), "median": float(np.median(valid_ndwi)),
                        "p05": float(np.percentile(valid_ndwi, 5)), "p95": float(np.percentile(valid_ndwi, 95))} if valid_ndwi.size else None
    ndwi_out_of_range = int(np.count_nonzero(valid & ((ndwi < -1.0) | (ndwi > 1.0))))
    nonpositive_reflectance = int(np.count_nonzero(valid & ((green <= 0) | (nir <= 0))))
    summary = {"scene_id": scene["scene_id"], "observation_datetime": scene["datetime"],
               "provider": scene.get("provider", "Earth Search"), "license": scene.get("license", "Copernicus Sentinel data terms"),
               "bbox_wgs84": scene.get("bbox_wgs84"),
               "threshold": threshold, "threshold_is_exploratory": True, "threshold_sensitivity": sensitivity,
               "crs": str(profile["crs"]), "transform": list(profile["transform"]),
               "dimensions": [int(profile["width"]), int(profile["height"])], "pixel_area_m2": area,
               "total_pixels": total, "valid_pixels": valid_count, "invalid_pixels": total - valid_count,
               "valid_coverage_percent": valid_count / total * 100 if total else 0,
               "water_pixels": water_count, "water_area_m2": water_count * area,
               "water_area_km2": water_count * area / 1_000_000,
               "water_percent_of_valid": water_count / valid_count * 100 if valid_count else None,
               "ndwi_statistics": ndwi_statistics,
               "ndwi_out_of_range_pixels": ndwi_out_of_range,
               "pixels_with_nonpositive_band_reflectance": nonpositive_reflectance,
               "negative_reflectance_pixels": int(negative_reflectance.sum()),
               "float32_roundoff_zeroed_band_values": int(roundoff_reflectance.sum()),
               "near_zero_denominator_pixels": int(near_zero_denominator.sum()),
               "invalid_reflectance_pixels": int(np.count_nonzero(candidate_valid & ~valid)),
               "reflectance_diagnostics": {"precision": "float64 scale/offset conversion",
                   "denominator_minimum": float(np.finfo(np.float32).eps),
                   "excluded_fraction_of_aoi": float(np.count_nonzero(candidate_valid & ~valid) / total) if total else 0.0,
                   "area_interpretation": "Observed valid pixels only; no extrapolation to unknown areas."},
               "reflectance_conversion": {"green": {"scale": green_scale, "offset": green_offset},
                                          "nir": {"scale": nir_scale, "offset": nir_offset},
                                          "applied_once": True},
               "scl_valid_classes": sorted(VALID_SCL), "scl_excluded_classes": sorted(BAD_SCL),
               "limitations": ["Exploratory NDWI threshold; not independently validated.",
                               "AOI may include land; area is not attributed exclusively to Powai Lake.",
                               "Invalid or cloud-obscured pixels remain unknown and are not extrapolated.",
                               "Pixels with negative corrected reflectance or a denominator no larger than float32 epsilon are excluded as unknown; NDWI is bounded only for non-negative reflectances.",
                               "Surface-water extent is not water volume or potable-water quality."],
               "algorithm_id": "sentinel2-ndwi", "algorithm_version": "1.2.0"}
    profile = dict(profile)
    _raster_bytes(output / "ndwi.tif", ndwi, profile, "float32", np.nan)
    _raster_bytes(output / "water-mask.tif", mask, profile, "uint8", UNKNOWN)
    _write_json(output / "water-extent.geojson", polygon_collection(mask, WATER, profile["transform"], profile["crs"],
                                                                       {"class": "water", "threshold": threshold, "sceneId": scene["scene_id"]}))
    _write_json(output / "water-nonwater.geojson", polygon_collection(mask, NON_WATER, profile["transform"], profile["crs"],
                                                                       {"class": "valid-non-water", "threshold": threshold}))
    _write_json(output / "water-unknown.geojson", polygon_collection(mask, UNKNOWN, profile["transform"], profile["crs"],
                                                                      {"class": "unknown-invalid"}))
    _write_json(output / "threshold-sensitivity.json", sensitivity)
    summary["processing_seconds"] = round(time.monotonic() - started, 3)
    _write_json(output / "water-analysis.json", summary)
    colors = np.zeros((*mask.shape, 3), dtype=np.uint8)
    colors[mask == NON_WATER] = (141, 127, 91)
    colors[mask == WATER] = (22, 111, 210)
    colors[mask == UNKNOWN] = (143, 148, 153)
    Image.fromarray(colors).save(output / "water-preview.png", optimize=True)
    return summary


def compare_masks(older: np.ndarray, newer: np.ndarray, profile: dict[str, Any],
                  observations: list[dict[str, Any]], output_dir: str | Path, threshold: float = 0.0) -> dict[str, Any]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    change, _ = classify_changes(older, newer)
    metrics = comparison_metrics(older, newer, profile["transform"])
    summary = {"observation_a": observations[0], "observation_b": observations[1], "threshold": threshold,
               "crs": str(profile["crs"]), "dimensions": [int(profile["width"]), int(profile["height"])], **metrics,
               "limitations": ["Exploratory NDWI threshold; no independent accuracy validation.",
                               "No validated lake boundary was applied; changes are not lake-specific.",
                               "Pixels invalid in either observation are unknown and excluded from change areas.",
                               "Two observations do not establish flood, drought, or causal explanation."]}
    _raster_bytes(output / "water-change-mask.tif", change, profile, "uint8", UNKNOWN)
    _write_json(output / "water-expansion.geojson", polygon_collection(change, EXPANSION, profile["transform"], profile["crs"],
                                                                          {"change": "expansion", "threshold": threshold}))
    _write_json(output / "water-depletion.geojson", polygon_collection(change, DEPLETION, profile["transform"], profile["crs"],
                                                                          {"change": "depletion", "threshold": threshold}))
    _write_json(output / "water-stable.geojson", polygon_collection(change, STABLE_WATER, profile["transform"], profile["crs"],
                                                                     {"change": "stable-water", "threshold": threshold}))
    _write_json(output / "water-stable-nonwater.geojson", polygon_collection(change, STABLE_NON_WATER, profile["transform"], profile["crs"],
                                                                             {"change": "stable-non-water", "threshold": threshold}))
    _write_json(output / "water-change-unknown.geojson", polygon_collection(change, UNKNOWN, profile["transform"], profile["crs"],
                                                                             {"change": "unknown-invalid-in-either-date", "threshold": threshold}))
    _write_json(output / "historical-comparison.json", summary)
    panel = np.concatenate([older, newer, change], axis=1)
    preview = np.zeros((*panel.shape, 3), dtype=np.uint8)
    preview[panel == UNKNOWN] = (143, 148, 153)
    preview[panel == 0] = (141, 127, 91)
    preview[panel == 1] = (22, 111, 210)
    preview[panel == EXPANSION] = (54, 180, 100)
    preview[panel == DEPLETION] = (215, 72, 67)
    image = Image.fromarray(preview, "RGB")
    image = image.resize((image.width, image.height + 28))
    draw = ImageDraw.Draw(image)
    draw.text((4, image.height - 22), "A older: non-water / water / unknown    B newer: same    Change: stable / expansion / depletion / unknown", fill="white")
    image.save(output / "water-comparison.png", optimize=True)
    return summary
