#!/usr/bin/env python3
"""Exploratory dual-polarization EOS-04 potential inundation analysis."""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np
import rasterio
from rasterio.features import geometry_mask, shapes
from rasterio.warp import transform_geom


ROOT = Path("experiments/satellite/output/flood/rasters")
OUTPUT = Path("experiments/satellite/output/flood/analysis")
BASE_PREFIX = "replacement-20240522"
NO_DATA = -9999.0
QUALITY_VALID = 128
QUALITY_LAYOVER = 16
QUALITY_SHADOW = 64
SCL_LOW_BACKSCATTER = 2
FILTERS = ("none", "median3-db")
ANGLE_TOLERANCES = (1.0, 2.0, 3.0)
WATER_THRESHOLD_OFFSETS = (-1.0, 0.0, 1.0)
CHANGE_PERCENTILES = (90.0, 95.0, 99.0)
CLASS_LABELS = {
    0: "Unknown/invalid",
    1: "Stable non-water candidate",
    2: "Persistent low-backscatter candidate",
    3: "Potential newly inundated area",
    4: "Potential water loss",
    5: "Low-backscatter transition without required HH decrease",
    6: "Low-backscatter transition without required HH increase",
    7: "Outside requested AOI",
}


def _read(path: Path) -> tuple[np.ndarray, dict]:
    if not path.is_file():
        raise FileNotFoundError("required raster not found: {}".format(path))
    with rasterio.open(path) as ds:
        if ds.count != 1 or ds.crs is None:
            raise ValueError("{} must be a single-band raster with a CRS".format(path))
        return ds.read(1), {
            "width": ds.width, "height": ds.height, "crs": ds.crs,
            "transform": ds.transform, "resolution": ds.res,
            "nodata": ds.nodata, "dtype": ds.dtypes[0], "profile": ds.profile.copy(),
        }


def _validate_aligned_profiles(profiles: dict) -> None:
    """Require a common pixel grid before pixelwise SAR comparisons."""
    if not profiles:
        raise ValueError("at least one raster profile is required")
    reference = next(iter(profiles.values()))
    for name, profile in profiles.items():
        if (profile["width"] != reference["width"] or profile["height"] != reference["height"]
                or profile["crs"] != reference["crs"] or profile["transform"] != reference["transform"]):
            raise ValueError("{} raster dimensions, CRS, or affine transform are not aligned".format(name))


def _quality_valid(mask: np.ndarray) -> np.ndarray:
    """EOS-04 QA code 128 denotes valid; layover, shadow, and 0 are invalid."""
    allowed = {0, QUALITY_LAYOVER, QUALITY_SHADOW, QUALITY_VALID}
    unexpected = set(int(value) for value in np.unique(mask)) - allowed
    if unexpected:
        raise ValueError("unexpected product quality classes: {}".format(sorted(unexpected)))
    return np.asarray(mask) == QUALITY_VALID


def _common_valid_mask(*masks: np.ndarray) -> np.ndarray:
    if not masks:
        raise ValueError("at least one validity mask is required")
    shape = np.asarray(masks[0]).shape
    if any(np.asarray(mask).shape != shape for mask in masks):
        raise ValueError("validity masks must have identical dimensions")
    return np.logical_and.reduce([np.asarray(mask, dtype=bool) for mask in masks])


def _incidence_compatible_mask(baseline_lia: np.ndarray, event_lia: np.ndarray,
                               common_valid: np.ndarray, tolerance_deg: float) -> np.ndarray:
    if baseline_lia.shape != event_lia.shape or baseline_lia.shape != common_valid.shape:
        raise ValueError("incidence-angle rasters and validity mask must be aligned")
    angle_valid = (np.isfinite(baseline_lia) & np.isfinite(event_lia)
                   & (baseline_lia != NO_DATA) & (event_lia != NO_DATA))
    return common_valid & angle_valid & (np.abs(baseline_lia - event_lia) <= tolerance_deg)


def _pixel_area(transform) -> float:
    area = abs(transform.a * transform.e - transform.b * transform.d)
    if not np.isfinite(area) or area <= 0:
        raise ValueError("raster affine transform has zero or invalid pixel area")
    return float(area)


def _inside_aoi_mask(bbox: list[float], profile: dict) -> np.ndarray:
    west, south, east, north = bbox
    aoi = {"type": "Polygon", "coordinates": [[[west, south], [east, south],
            [east, north], [west, north], [west, south]]]}
    projected = transform_geom("EPSG:4326", profile["crs"], aoi)
    return ~geometry_mask([projected], out_shape=(profile["height"], profile["width"]),
                          transform=profile["transform"], all_touched=False)


def _gamma0_to_db(values: np.ndarray, valid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Convert only finite, valid, positive linear Gamma0 values to dB."""
    if values.shape != valid.shape:
        raise ValueError("Gamma0 data and validity mask must have identical dimensions")
    usable = np.asarray(valid, dtype=bool) & np.isfinite(values) & (values > 0)
    result = np.full(values.shape, np.nan, dtype=np.float32)
    result[usable] = 10.0 * np.log10(values[usable])
    return result, usable


def _otsu(values: np.ndarray, bins: int = 512) -> dict:
    values = np.asarray(values, dtype=np.float64)
    values = values[np.isfinite(values)]
    if values.size < 2 or float(values.min()) == float(values.max()):
        raise ValueError("Otsu threshold requires at least two distinct finite values")
    lo, hi = np.percentile(values, [0.5, 99.5])
    clipped_for_fit = values[(values >= lo) & (values <= hi)]
    counts, edges = np.histogram(clipped_for_fit, bins=bins, range=(lo, hi))
    centers = (edges[:-1] + edges[1:]) / 2.0
    weight_low = np.cumsum(counts).astype(np.float64)
    weight_high = clipped_for_fit.size - weight_low
    sum_low = np.cumsum(counts * centers)
    total_sum = sum_low[-1]
    mean_low = np.divide(sum_low, weight_low, out=np.zeros_like(sum_low), where=weight_low > 0)
    mean_high = np.divide(total_sum - sum_low, weight_high,
                          out=np.zeros_like(sum_low), where=weight_high > 0)
    between = weight_low * weight_high * (mean_low - mean_high) ** 2
    between[(weight_low == 0) | (weight_high == 0)] = 0
    index = int(np.argmax(between))
    threshold = float(centers[index])
    class_low = values <= threshold
    low, high = values[class_low], values[~class_low]
    eta_squared = float(between[index] / (clipped_for_fit.size ** 2 * np.var(clipped_for_fit)))
    return {
        "threshold_db": threshold,
        "method": "Otsu between-class variance on pooled baseline/event dB values",
        "histogram_bins": bins,
        "fit_percentile_range": [0.5, 99.5],
        "valid_sample_count": int(values.size),
        "low_backscatter_fraction": float(class_low.mean()),
        "low_class_mean_db": float(low.mean()) if low.size else None,
        "high_class_mean_db": float(high.mean()) if high.size else None,
        "between_class_variance_ratio_eta_squared": eta_squared,
        "interpretation": "Data-driven two-class backscatter split; class names remain exploratory and are not independently validated as water/non-water.",
    }


def _masked_median3(values_db: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """3x3 median in dB using only valid neighbors; invalid centers stay NaN."""
    height, width = values_db.shape
    padded_values = np.pad(values_db, ((1, 1), (1, 1)), mode="constant", constant_values=0)
    padded_valid = np.pad(valid, ((1, 1), (1, 1)), mode="constant", constant_values=False)
    stack = np.empty((9, height, width), dtype=np.float32)
    position = 0
    for row in range(3):
        for col in range(3):
            tile = padded_values[row:row + height, col:col + width]
            tile_valid = padded_valid[row:row + height, col:col + width]
            stack[position] = np.where(tile_valid, tile, np.inf)
            position += 1
    neighbor_count = np.isfinite(stack).sum(axis=0)
    ordered = np.sort(stack, axis=0)
    low_index = np.maximum(0, (neighbor_count - 1) // 2)
    high_index = np.maximum(0, neighbor_count // 2)
    low = np.take_along_axis(ordered, low_index[None, :, :], axis=0)[0]
    high = np.take_along_axis(ordered, high_index[None, :, :], axis=0)[0]
    result = ((low + high) / 2.0).astype(np.float32)
    result[(neighbor_count == 0) | ~valid] = np.nan
    return result


def _distribution(values: np.ndarray, valid: np.ndarray) -> dict:
    samples = values[valid].astype(np.float64)
    if not samples.size:
        return {"valid_pixels": 0}
    quantiles = np.percentile(samples, [1, 5, 25, 50, 75, 95, 99])
    return {
        "minimum_db": float(samples.min()), "maximum_db": float(samples.max()),
        "mean_db": float(samples.mean()), "stddev_db": float(samples.std()),
        "p01_db": float(quantiles[0]), "p05_db": float(quantiles[1]),
        "p25_db": float(quantiles[2]), "median_db": float(quantiles[3]),
        "p75_db": float(quantiles[4]), "p95_db": float(quantiles[5]),
        "p99_db": float(quantiles[6]), "valid_pixels": int(samples.size),
    }


def _numeric_summary(values: np.ndarray, valid: np.ndarray, unit: str) -> dict:
    samples = values[valid].astype(np.float64)
    if not samples.size:
        return {"valid_pixels": 0, "units": unit}
    q = np.percentile(samples, [1, 5, 50, 95, 99])
    return {
        "minimum": float(samples.min()), "maximum": float(samples.max()),
        "mean": float(samples.mean()), "median": float(q[2]),
        "p01": float(q[0]), "p05": float(q[1]), "p95": float(q[3]),
        "p99": float(q[4]), "valid_pixels": int(samples.size), "units": unit,
    }


def _water_states(base_low: np.ndarray, event_low: np.ndarray, delta_hh: np.ndarray,
                  delta_threshold: float, valid: np.ndarray,
                  inside_aoi: np.ndarray | None = None) -> tuple[np.ndarray, dict]:
    if inside_aoi is None:
        inside_aoi = np.ones(valid.shape, dtype=bool)
    valid_inside = valid & inside_aoi
    classes = np.zeros(valid.shape, dtype=np.uint8)
    classes[~inside_aoi] = 7
    stable_nonwater = valid_inside & ~base_low & ~event_low
    persistent = valid_inside & base_low & event_low
    expansion = valid_inside & ~base_low & event_low
    depletion = valid_inside & base_low & ~event_low
    potential_new = expansion & (delta_hh <= -delta_threshold)
    uncertain_new = expansion & ~potential_new
    potential_loss = depletion & (delta_hh >= delta_threshold)
    uncertain_loss = depletion & ~potential_loss
    classes[stable_nonwater] = 1
    classes[persistent] = 2
    classes[potential_new] = 3
    classes[potential_loss] = 4
    classes[uncertain_new] = 5
    classes[uncertain_loss] = 6
    stats = {
        "stable_nonwater_pixels": int(stable_nonwater.sum()),
        "persistent_water_candidate_pixels": int(persistent.sum()),
        "potential_new_inundation_pixels": int(potential_new.sum()),
        "potential_water_loss_pixels": int(potential_loss.sum()),
        "unresolved_nonwater_to_water_transition_pixels": int(uncertain_new.sum()),
        "unresolved_water_to_nonwater_transition_pixels": int(uncertain_loss.sum()),
        "baseline_water_candidate_pixels": int((valid & base_low).sum()),
        "event_water_candidate_pixels": int((valid & event_low).sum()),
        "unknown_pixels": int((inside_aoi & ~valid).sum()),
    }
    return classes, stats


def _area_summary(classes: np.ndarray, class_stats: dict, total_pixels: int,
                  pixel_area_m2: float, valid_mask: np.ndarray,
                  inside_aoi: np.ndarray) -> dict:
    counts = {int(key): int(value) for key, value in zip(*np.unique(classes, return_counts=True))}
    areas = {CLASS_LABELS[code]: {
        "pixels": counts.get(code, 0),
        "area_m2": counts.get(code, 0) * pixel_area_m2,
        "area_km2": counts.get(code, 0) * pixel_area_m2 / 1_000_000.0,
    } for code in CLASS_LABELS}
    valid_count = int(valid_mask.sum())
    inside_count = int(inside_aoi.sum())
    outside_count = total_pixels - inside_count
    baseline_count = class_stats["baseline_water_candidate_pixels"]
    event_count = class_stats["event_water_candidate_pixels"]
    persistent_count = class_stats["persistent_water_candidate_pixels"]
    expansion_count = (class_stats["potential_new_inundation_pixels"]
                       + class_stats["unresolved_nonwater_to_water_transition_pixels"])
    depletion_count = (class_stats["potential_water_loss_pixels"]
                       + class_stats["unresolved_water_to_nonwater_transition_pixels"])
    return {
        "class_counts": counts,
        "class_areas": areas,
        "total_raster_footprint": {"pixels": total_pixels, "area_m2": total_pixels * pixel_area_m2,
                                    "area_km2": total_pixels * pixel_area_m2 / 1_000_000.0},
        "valid_analysis_area": {"pixels": valid_count, "area_m2": valid_count * pixel_area_m2,
                                 "area_km2": valid_count * pixel_area_m2 / 1_000_000.0,
                                 "coverage_percent_of_aoi_pixels": 100.0*valid_count/inside_count if inside_count else 0.0},
        "unknown_observation_area": {"pixels": inside_count-valid_count,
                                     "area_m2": (inside_count-valid_count)*pixel_area_m2,
                                     "area_km2": (inside_count-valid_count)*pixel_area_m2/1_000_000.0,
                                     "coverage_percent_of_aoi_pixels":100.0*(inside_count-valid_count)/inside_count if inside_count else 0.0},
        "outside_aoi_area": {"pixels": outside_count, "area_m2": outside_count*pixel_area_m2,
                             "area_km2": outside_count*pixel_area_m2/1_000_000.0},
        "baseline_water_candidate_area": {"pixels": baseline_count, "area_m2": baseline_count*pixel_area_m2,
                                           "area_km2": baseline_count*pixel_area_m2/1_000_000.0},
        "event_water_candidate_area": {"pixels": event_count, "area_m2": event_count*pixel_area_m2,
                                        "area_km2": event_count*pixel_area_m2/1_000_000.0},
        "persistent_water_candidate_area": {"pixels": persistent_count, "area_m2": persistent_count*pixel_area_m2,
                                             "area_km2": persistent_count*pixel_area_m2/1_000_000.0},
        "potential_new_inundation_area": {"pixels": class_stats["potential_new_inundation_pixels"],
                                           "area_m2": class_stats["potential_new_inundation_pixels"]*pixel_area_m2,
                                           "area_km2": class_stats["potential_new_inundation_pixels"]*pixel_area_m2/1_000_000.0},
        "potential_water_loss_area": {"pixels": class_stats["potential_water_loss_pixels"],
                                      "area_m2": class_stats["potential_water_loss_pixels"]*pixel_area_m2,
                                      "area_km2": class_stats["potential_water_loss_pixels"]*pixel_area_m2/1_000_000.0},
        "geometry_compatible_usable_area": {"pixels": valid_count, "area_m2": valid_count*pixel_area_m2,
                                            "area_km2": valid_count*pixel_area_m2/1_000_000.0},
        "unresolved_transition_area": {
            "pixels": class_stats["unresolved_nonwater_to_water_transition_pixels"] + class_stats["unresolved_water_to_nonwater_transition_pixels"],
            "area_m2": (class_stats["unresolved_nonwater_to_water_transition_pixels"] + class_stats["unresolved_water_to_nonwater_transition_pixels"])*pixel_area_m2,
            "area_km2": (class_stats["unresolved_nonwater_to_water_transition_pixels"] + class_stats["unresolved_water_to_nonwater_transition_pixels"])*pixel_area_m2/1_000_000.0,
        },
        "state_conservation": {
            "event_minus_baseline_water_candidate_pixels": event_count-baseline_count,
            "expansion_minus_depletion_candidate_pixels": expansion_count-depletion_count,
            "event_minus_baseline_water_candidate_area_m2": (event_count-baseline_count)*pixel_area_m2,
            "expansion_minus_depletion_candidate_area_m2": (expansion_count-depletion_count)*pixel_area_m2,
            "passed": (event_count-baseline_count)==(expansion_count-depletion_count),
            "area_identity_passed": abs((event_count-baseline_count)*pixel_area_m2-
                                         (expansion_count-depletion_count)*pixel_area_m2) < 1e-6,
            "note": "Transition candidates include changes that do not meet the HH change threshold; those remain explicitly unresolved classes 5 and 6.",
        },
    }


def _write_raster(path: Path, array: np.ndarray, profile: dict, dtype: str, nodata) -> None:
    output_profile = profile.copy()
    output_profile.update(driver="GTiff", count=1, dtype=dtype, nodata=nodata,
                          compress="deflate", tiled=True, blockxsize=256, blockysize=256)
    with rasterio.open(path, "w", **output_profile) as ds:
        ds.write(array.astype(dtype, copy=False), 1)


def _write_geojson(path: Path, classification: np.ndarray, transform, crs) -> int:
    flood = classification == 3
    features = []
    # Four-connectivity keeps corner-touching pixels as separate polygons;
    # eight-connectivity can create self-intersecting rings at diagonal joins.
    for geometry, value in shapes(np.ones(classification.shape, dtype=np.uint8),
                                  mask=flood, transform=transform, connectivity=4):
        if not value:
            continue
        geom = transform_geom(crs, "EPSG:4326", geometry, precision=7)
        features.append({"type": "Feature", "properties": {"class": "potential_new_inundation"},
                         "geometry": geom})
    payload = {"type": "FeatureCollection", "name": "exploratory_potential_inundation",
               "features": features}
    path.write_text(json.dumps(payload, allow_nan=False, separators=(",", ":")) + "\n")
    return len(features)


def _preview(path: Path, baseline_mask: np.ndarray, event_mask: np.ndarray,
             classification: np.ndarray) -> None:
    mask_cmap = ListedColormap(["#353b45", "#b8c1cc", "#2166ac"])
    class_cmap = ListedColormap(["#353b45", "#b8c1cc", "#2166ac", "#d73027",
                                 "#fdae61", "#fddbc7", "#c2a5cf", "#ffffff"])
    fig, axes = plt.subplots(1, 3, figsize=(15, 6), constrained_layout=True)
    axes[0].imshow(baseline_mask, cmap=mask_cmap, vmin=0, vmax=2, interpolation="nearest")
    axes[0].set_title("May 22 baseline candidates")
    axes[1].imshow(event_mask, cmap=mask_cmap, vmin=0, vmax=2, interpolation="nearest")
    axes[1].set_title("June 25 event candidates")
    axes[2].imshow(classification, cmap=class_cmap, vmin=0, vmax=7, interpolation="nearest")
    axes[2].set_title("Exploratory change classes")
    for ax in axes:
        ax.set_axis_off()
    legend = [
        Patch(color="#2166ac", label="Low-backscatter water candidate"),
        Patch(color="#d73027", label="Potential newly inundated"),
        Patch(color="#fdae61", label="Potential water loss"),
        Patch(color="#fddbc7", label="Unresolved expansion candidate"),
        Patch(color="#c2a5cf", label="Unresolved loss candidate"),
        Patch(color="#353b45", label="Unknown/invalid"),
        Patch(color="#b8c1cc", label="Stable non-water candidate"),
        Patch(color="#ffffff", label="Outside requested AOI"),
    ]
    fig.legend(handles=legend, loc="lower center", ncol=4, fontsize=8)
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def _sensitivity_case(valid_hh: np.ndarray, valid_dual: np.ndarray,
                      base_db: dict, event_db: dict, thresholds: dict,
                      hh_delta: np.ndarray, offset: float, delta_q: float,
                      delta_cut: float, pixel_area: float,
                      inside_aoi: np.ndarray) -> dict:
    hh_cut = thresholds["hh"]["threshold_db"] + offset
    hv_cut = thresholds["hv"]["threshold_db"] + offset
    hh_base, hh_event = base_db["hh"], event_db["hh"]
    hv_base, hv_event = base_db["hv"], event_db["hv"]
    strategies = {}
    for name, valid, base_low, event_low in (
        ("hh_only", valid_hh, hh_base <= hh_cut, hh_event <= hh_cut),
        ("hh_hv_supported", valid_dual,
         (hh_base <= hh_cut) & (hv_base <= hv_cut),
         (hh_event <= hh_cut) & (hv_event <= hv_cut)),
    ):
        classes, stats = _water_states(base_low, event_low, hh_delta, delta_cut, valid, inside_aoi)
        counts = {int(k): int(v) for k, v in zip(*np.unique(classes, return_counts=True))}
        strategies[name] = {
            "baseline_water_candidate_pixels": stats["baseline_water_candidate_pixels"],
            "event_water_candidate_pixels": stats["event_water_candidate_pixels"],
            "persistent_pixels": stats["persistent_water_candidate_pixels"],
            "potential_new_inundation_pixels": stats["potential_new_inundation_pixels"],
            "potential_water_loss_pixels": stats["potential_water_loss_pixels"],
            "unresolved_transition_pixels": stats["unresolved_nonwater_to_water_transition_pixels"] + stats["unresolved_water_to_nonwater_transition_pixels"],
            "unknown_pixels": stats["unknown_pixels"],
            "potential_new_inundation_area_m2": stats["potential_new_inundation_pixels"] * pixel_area,
            "potential_new_inundation_area_km2": stats["potential_new_inundation_pixels"] * pixel_area / 1_000_000.0,
            "class_counts": counts,
        }
    return {
        "water_threshold_offset_db": offset,
        "hh_threshold_db": hh_cut,
        "hv_threshold_db": hv_cut,
        "hh_change_cutoff_quantile_on_stable_nonwater_percent": delta_q,
        "hh_change_cutoff_db": delta_cut,
        "strategies": strategies,
    }


def analyze(incidence_tolerance_deg: float = 2.0, speckle_filter: str = "median3-db",
            water_threshold_offset_db: float = 0.0, change_percentile: float = 95.0) -> dict:
    started = time.monotonic()
    if incidence_tolerance_deg not in ANGLE_TOLERANCES:
        raise ValueError("incidence tolerance must be one of {}".format(ANGLE_TOLERANCES))
    if speckle_filter not in FILTERS:
        raise ValueError("speckle filter must be one of {}".format(FILTERS))
    if change_percentile not in CHANGE_PERCENTILES:
        raise ValueError("change percentile must be one of {}".format(CHANGE_PERCENTILES))

    names = {
        "baseline_hh": BASE_PREFIX + "-hh.tif", "baseline_hv": BASE_PREFIX + "-hv.tif",
        "event_hh": "event-hh.tif", "event_hv": "event-hv.tif",
        "baseline_mask": BASE_PREFIX + "-quality-mask.tif", "event_mask": "event-quality-mask.tif",
        "baseline_lia": BASE_PREFIX + "-lia.tif", "event_lia": "event-lia.tif",
    }
    arrays, profiles = {}, {}
    for key, filename in names.items():
        arrays[key], profiles[key] = _read(ROOT / filename)
    ref = profiles["baseline_hh"]
    try:
        _validate_aligned_profiles(profiles)
        grid_equal = True
    except ValueError:
        grid_equal = False
        raise ValueError("all eight input rasters must have identical dimensions, CRS, and affine transform")
    if ref["dtype"] != "float32" or profiles["baseline_mask"]["dtype"] != "uint16":
        raise ValueError("unexpected calibrated backscatter or quality-mask data type")
    for key in ("baseline_hh", "baseline_hv", "event_hh", "event_hv"):
        if profiles[key]["nodata"] != NO_DATA:
            raise ValueError("{} NoData does not match calibrated Gamma0 convention".format(key))
    for key in ("baseline_mask", "event_mask"):
        if profiles[key]["nodata"] is not None:
            raise ValueError("quality masks must preserve categorical class values without a NoData code")

    base_meta_path = ROOT / (BASE_PREFIX + "-metadata.json")
    event_meta_path = ROOT / "metadata.json"
    base_meta, event_meta = json.loads(base_meta_path.read_text()), json.loads(event_meta_path.read_text())
    baseline_units = base_meta["calibration"]["units"].split(";")[0].strip().lower()
    event_units = event_meta["calibration_method"]["units"].split(";")[0].strip().lower()
    if baseline_units != event_units:
        raise ValueError("baseline/event calibrated representations differ")
    if "Gamma0" not in base_meta["calibration"]["source_representation"] or "Gamma0" not in event_meta["calibration_method"]["source_representation"]:
        raise ValueError("inputs are not verified Gamma0 representations")

    west, south, east, north = base_meta["aoi_bbox_epsg4326"]
    inside_aoi = _inside_aoi_mask([west, south, east, north], ref)
    if not inside_aoi.any():
        raise ValueError("requested AOI does not overlap the raster grid")

    total = int(arrays["baseline_hh"].size)
    pixel_area = _pixel_area(ref["transform"])
    masks = {"baseline": _quality_valid(arrays["baseline_mask"]) & inside_aoi,
             "event": _quality_valid(arrays["event_mask"]) & inside_aoi}
    quality_common = _common_valid_mask(masks["baseline"], masks["event"])
    quality_classes = {}
    for name in ("baseline", "event"):
        values, unique_counts = np.unique(arrays[name + "_mask"], return_counts=True)
        quality_classes[name] = {str(int(k)): int(v) for k, v in zip(values, unique_counts)}
        inside_values, inside_counts = np.unique(arrays[name + "_mask"][inside_aoi], return_counts=True)
        quality_classes[name + "_inside_aoi"] = {str(int(k)): int(v) for k, v in zip(inside_values, inside_counts)}
    lia_base, lia_event = arrays["baseline_lia"], arrays["event_lia"]
    liaison_valid = np.isfinite(lia_base) & np.isfinite(lia_event) & (lia_base != NO_DATA) & (lia_event != NO_DATA)
    angle_difference = np.abs(lia_base.astype(np.float32) - lia_event.astype(np.float32))

    gamma_valid = {}
    db_unfiltered, db_filtered = {"baseline": {}, "event": {}}, {"baseline": {}, "event": {}}
    nonpositive_by_raster = {}
    pols = ("hh", "hv")
    for scene in ("baseline", "event"):
        for pol in pols:
            key = scene + "_" + pol
            raw = arrays[key].astype(np.float32)
            valid_sensor = (masks[scene] & np.isfinite(raw) & (raw != NO_DATA))
            nonpositive = valid_sensor & (raw <= 0)
            nonpositive_by_raster[key] = int(nonpositive.sum())
            db, positive = _gamma0_to_db(raw, valid_sensor)
            gamma_valid[key] = positive
            db_unfiltered[scene][pol] = db
            db_filtered[scene][pol] = _masked_median3(db, positive)

    radar_valid = quality_common & liaison_valid
    raster_valid = radar_valid.copy()
    for scene in ("baseline", "event"):
        for pol in pols:
            raster_valid &= np.isfinite(arrays[scene + "_" + pol]) & (arrays[scene + "_" + pol] != NO_DATA)
    incidence_counts = {}
    for tolerance in ANGLE_TOLERANCES:
        accepted = radar_valid & inside_aoi & (angle_difference <= tolerance)
        incidence_counts[str(tolerance)] = {
            "geometry_compatible_pixels": int(accepted.sum()),
            "geometry_compatible_area_m2": float(accepted.sum()*pixel_area),
            "geometry_compatible_area_km2": float(accepted.sum()*pixel_area/1_000_000.0),
            "geometry_compatible_coverage_percent_of_aoi_pixels": float(100.0*accepted.sum()/inside_aoi.sum()),
            "geometry_excluded_pixels_from_common_raster_valid": int((raster_valid & ~accepted).sum()),
            "angle_comparable_pixels_before_tolerance": int((raster_valid & liaison_valid).sum()),
            "valid_coverage_percent_of_footprint": float(100.0 * accepted.sum() / total),
        }

    positive_any_by_pol = {}
    for pol in pols:
        positive_any_by_pol[pol] = gamma_valid["baseline_" + pol] & gamma_valid["event_" + pol]
    # Geometry-compatible positive pixels for each comparison representation.
    selected_angle_mask = _incidence_compatible_mask(lia_base, lia_event, raster_valid, incidence_tolerance_deg)
    valid_hh = selected_angle_mask & positive_any_by_pol["hh"]
    valid_dual = valid_hh & positive_any_by_pol["hv"]
    nonpositive_unique = {
        "hh_either_observation": int((quality_common & liaison_valid & inside_aoi & ~positive_any_by_pol["hh"]).sum()),
        "hv_either_observation": int((quality_common & liaison_valid & inside_aoi & ~positive_any_by_pol["hv"]).sum()),
        "any_polarization_or_date": int((quality_common & liaison_valid & inside_aoi & ~(
            positive_any_by_pol["hh"] & positive_any_by_pol["hv"]
        )).sum()),
        "after_geometry_tolerance_hh_any": int((selected_angle_mask & ~positive_any_by_pol["hh"]).sum()),
        "after_geometry_tolerance_hv_any": int((selected_angle_mask & ~positive_any_by_pol["hv"]).sum()),
    }

    selected_base_db = {p: (db_filtered if speckle_filter == "median3-db" else db_unfiltered)["baseline"][p] for p in pols}
    selected_event_db = {p: (db_filtered if speckle_filter == "median3-db" else db_unfiltered)["event"][p] for p in pols}
    threshold_info = {}
    for pol in pols:
        sample_valid_base = selected_angle_mask & np.isfinite(selected_base_db[pol])
        sample_valid_event = selected_angle_mask & np.isfinite(selected_event_db[pol])
        pooled = np.concatenate([selected_base_db[pol][sample_valid_base], selected_event_db[pol][sample_valid_event]])
        threshold_info[pol] = _otsu(pooled)
    hh_threshold = threshold_info["hh"]["threshold_db"] + water_threshold_offset_db
    hv_threshold = threshold_info["hv"]["threshold_db"] + water_threshold_offset_db

    base_water_hh = selected_base_db["hh"] <= hh_threshold
    event_water_hh = selected_event_db["hh"] <= hh_threshold
    base_water_dual = base_water_hh & (selected_base_db["hv"] <= hv_threshold)
    event_water_dual = event_water_hh & (selected_event_db["hv"] <= hv_threshold)
    hh_delta = selected_event_db["hh"] - selected_base_db["hh"]
    stable_nonwater_for_delta = valid_dual & ~base_water_dual & ~event_water_dual
    if stable_nonwater_for_delta.sum() < 100:
        raise ValueError("insufficient data-defined stable non-water population for change cutoff")
    stable_change_abs = np.abs(hh_delta[stable_nonwater_for_delta].astype(np.float64))
    delta_thresholds = {str(q): float(np.percentile(stable_change_abs, q)) for q in CHANGE_PERCENTILES}
    if str(change_percentile) not in delta_thresholds:
        raise ValueError("selected change percentile is unavailable")
    change_cutoff = delta_thresholds[str(change_percentile)]

    classification, class_stats = _water_states(base_water_dual, event_water_dual,
                                                 hh_delta, change_cutoff, valid_dual, inside_aoi)
    hh_only_classification, hh_only_stats = _water_states(base_water_hh, event_water_hh,
                                                           hh_delta, change_cutoff, valid_hh, inside_aoi)
    main_area = _area_summary(classification, class_stats, total, pixel_area, valid_dual, inside_aoi)
    hh_only_area = _area_summary(hh_only_classification, hh_only_stats, total, pixel_area, valid_hh, inside_aoi)
    expected_sum = int(np.count_nonzero(classification == 0)) + sum(int(np.count_nonzero(classification == i)) for i in range(1, 8))
    if expected_sum != total:
        raise AssertionError("classification counts do not sum to footprint")
    if not main_area["state_conservation"]["passed"]:
        raise AssertionError("baseline/event water candidate transition conservation failed")
    if class_stats["potential_new_inundation_pixels"] > class_stats["event_water_candidate_pixels"]:
        raise AssertionError("potential new inundation exceeds event water candidates")

    filter_effect = {}
    for scene in ("baseline", "event"):
        for pol in pols:
            raw, filtered = db_unfiltered[scene][pol], db_filtered[scene][pol]
            valid = np.isfinite(raw) & np.isfinite(filtered)
            differences = np.abs(filtered[valid].astype(np.float64) - raw[valid].astype(np.float64))
            filter_effect[scene + "_" + pol] = {
                "valid_centers": int(differences.size),
                "mean_absolute_change_db": float(differences.mean()) if differences.size else None,
                "median_absolute_change_db": float(np.median(differences)) if differences.size else None,
                "p95_absolute_change_db": float(np.percentile(differences, 95)) if differences.size else None,
                "pixels_changed_more_than_1_db_percent": float(100.0*np.count_nonzero(differences>1.0)/differences.size) if differences.size else None,
                "pixels_changed_more_than_3_db_percent": float(100.0*np.count_nonzero(differences>3.0)/differences.size) if differences.size else None,
            }

    distributions = {}
    for scene in ("baseline", "event"):
        distributions[scene] = {}
        for pol in pols:
            distribution_valid = selected_angle_mask & np.isfinite(selected_base_db[pol] if scene == "baseline" else selected_event_db[pol])
            raw_db = db_unfiltered[scene][pol]
            filt_db = db_filtered[scene][pol]
            sensor_valid = np.isfinite(raw_db)
            distributions[scene][pol] = {
                "unfiltered": _distribution(raw_db, sensor_valid & selected_angle_mask),
                "median3_db": _distribution(filt_db, np.isfinite(filt_db) & selected_angle_mask),
            }

    sensitivity = []
    for filter_name in FILTERS:
        db_set = db_filtered if filter_name == "median3-db" else db_unfiltered
        for tolerance in ANGLE_TOLERANCES:
            angle_mask = raster_valid & inside_aoi & (angle_difference <= tolerance)
            valid_s_hh = angle_mask & positive_any_by_pol["hh"]
            valid_s_dual = valid_s_hh & positive_any_by_pol["hv"]
            base_s = {p: db_set["baseline"][p] for p in pols}
            event_s = {p: db_set["event"][p] for p in pols}
            thresholds_s = {}
            for pol in pols:
                bs = angle_mask & np.isfinite(base_s[pol])
                es = angle_mask & np.isfinite(event_s[pol])
                thresholds_s[pol] = _otsu(np.concatenate([base_s[pol][bs],event_s[pol][es]]))
            hh_s_delta = event_s["hh"] - base_s["hh"]
            bwater_hh = base_s["hh"] <= thresholds_s["hh"]["threshold_db"]
            ewater_hh = event_s["hh"] <= thresholds_s["hh"]["threshold_db"]
            bwater_dual = bwater_hh & (base_s["hv"] <= thresholds_s["hv"]["threshold_db"])
            ewater_dual = ewater_hh & (event_s["hv"] <= thresholds_s["hv"]["threshold_db"])
            stable = valid_s_dual & ~bwater_dual & ~ewater_dual
            stable_abs = np.abs(hh_s_delta[stable].astype(np.float64))
            if stable_abs.size < 100:
                continue
            delta_cuts = {str(q): float(np.percentile(stable_abs,q)) for q in CHANGE_PERCENTILES}
            for offset in WATER_THRESHOLD_OFFSETS:
                for q in CHANGE_PERCENTILES:
                    case = _sensitivity_case(valid_s_hh,valid_s_dual,base_s,event_s,thresholds_s,
                                             hh_s_delta,offset,q,delta_cuts[str(q)],pixel_area,inside_aoi)
                    case.update({"speckle_filter":filter_name,"incidence_angle_tolerance_deg":tolerance,
                                 "otsu_hh_threshold_db":thresholds_s["hh"]["threshold_db"],
                                 "otsu_hv_threshold_db":thresholds_s["hv"]["threshold_db"]})
                    sensitivity.append(case)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    baseline_mask = np.zeros(classification.shape, dtype=np.uint8)
    event_mask = np.zeros(classification.shape, dtype=np.uint8)
    baseline_mask[valid_dual] = 1
    baseline_mask[valid_dual & base_water_dual] = 2
    event_mask[valid_dual] = 1
    event_mask[valid_dual & event_water_dual] = 2
    change_hh_out = np.full(classification.shape, NO_DATA, dtype=np.float32)
    change_hv_out = np.full(classification.shape, NO_DATA, dtype=np.float32)
    hh_change_valid = valid_hh & np.isfinite(hh_delta)
    hv_delta = selected_event_db["hv"] - selected_base_db["hv"]
    hv_change_valid = valid_dual & np.isfinite(hv_delta)
    change_hh_out[hh_change_valid] = hh_delta[hh_change_valid]
    change_hv_out[hv_change_valid] = hv_delta[hv_change_valid]
    profile = ref["profile"]
    raster_outputs = {
        "baseline-water-mask.tif": (baseline_mask,"uint8",0),
        "event-water-mask.tif": (event_mask,"uint8",0),
        "hh-backscatter-change.tif": (change_hh_out,"float32",NO_DATA),
        "hv-backscatter-change.tif": (change_hv_out,"float32",NO_DATA),
        "flood-classification.tif": (classification,"uint8",0),
    }
    for filename,(data,dtype,nodata) in raster_outputs.items():
        _write_raster(OUTPUT/filename,data,profile,dtype,nodata)
    geojson_features = _write_geojson(OUTPUT/"potential-inundation.geojson",classification,
                                      ref["transform"],ref["crs"])
    _preview(OUTPUT/"flood-preview.png",baseline_mask,event_mask,classification)

    metadata = {
        "status":"exploratory_potential_inundation_only",
        "aoi_bbox_epsg4326":[west,south,east,north],
        "aoi_rasterization":"Pixel centers inside the source geographic bounding box are analyzed; pixel-aligned raster footprint is reported separately.",
        "source_scenes":{
            "baseline":{"id":base_meta["baseline_scene_id"],"datetime":base_meta["baseline_datetime"]},
            "event":{"id":event_meta["observations"]["event"]["scene_id"],"datetime":event_meta["observations"]["event"]["datetime"]},
        },
        "geometry_diagnostics":base_meta.get("geometry_assessment",{}),
        "input_validation":{
            "all_dimensions_crs_affines_identical":grid_equal,
            "grid":{"width":ref["width"],"height":ref["height"],"crs":str(ref["crs"]),
                    "resolution_m":list(ref["resolution"]),"transform":list(ref["transform"])},
            "calibrated_representation":"dimensionless linear Gamma0; dB conversion applied once to positive values only",
            "compatible_calibrated_units":baseline_units==event_units,
            "nodata_values_preserved":True,
            "quality_mask_class_semantics":{"128":"valid observation","16":"layover","64":"radar shadow","0":"outside product coverage"},
            "quality_mask_semantics_source":"EOS-04 Level-2B product specification; values are interpreted as product QA codes, not backscatter classes.",
            "quality_mask_counts":quality_classes,
            "pixels_inside_aoi":int(inside_aoi.sum()),
            "pixels_outside_aoi_in_snapped_raster_footprint":int(total-inside_aoi.sum()),
            "outside_aoi_area_m2":float((total-inside_aoi.sum())*pixel_area),
            "common_valid_observation_pixels_before_angle_and_log_domain":int(raster_valid.sum()),
            "common_valid_observation_area_m2_before_angle_and_log_domain":float(raster_valid.sum()*pixel_area),
            "common_valid_observation_area_km2_before_angle_and_log_domain":float(raster_valid.sum()*pixel_area/1_000_000.0),
            "common_valid_observation_coverage_percent_of_aoi_pixels":float(100.0*raster_valid.sum()/inside_aoi.sum()),
            "local_incidence_angle":{"selected_tolerance_deg":incidence_tolerance_deg,
                                      "absolute_difference_statistics_deg":_numeric_summary(angle_difference,liaison_valid,"degrees"),
                                      "counts_by_tolerance":incidence_counts},
        },
        "pixel_area_m2":float(pixel_area),
        "nonpositive_gamma0_observations":{
            "per_raster_counts":nonpositive_by_raster,
            "unique_pixels_excluded_by_polarization_or_date":nonpositive_unique,
            "effect":"Nonpositive, otherwise quality-valid Gamma0 values were retained in inputs but excluded from logarithmic conversion and classification; no arbitrary floor was applied.",
            "positive_hh_pair_pixels_after_geometry":int(valid_hh.sum()),
            "positive_hh_hv_pair_pixels_after_geometry":int(valid_dual.sum()),
            "usable_hh_hv_coverage_percent_of_footprint":float(100.0*valid_dual.sum()/total),
            "usable_hh_hv_coverage_percent_of_aoi_pixels":float(100.0*valid_dual.sum()/inside_aoi.sum()),
        },
        "speckle_filter":{
            "selected":speckle_filter,
            "method":"Validity-aware 3x3 median in dB; only positive finite Gamma0 neighbors from valid-quality pixels are used; invalid centers remain invalid.",
            "filter_effect_by_raster":filter_effect,
            "spatial_detail_limit":"A 3x3 median can remove isolated detections and narrow features; unfiltered results are retained in sensitivity analysis.",
        },
        "backscatter_distributions_db":distributions,
        "water_thresholds":{
            "hh":threshold_info["hh"],"hv":threshold_info["hv"],
            "selected_offset_db":water_threshold_offset_db,
            "delta_threshold_derivation":"Selected HH change cutoff is the configured percentile of absolute HH dB change within pixels classified as non-water candidates in both observations by the dual-polarization Otsu split.",
            "stable_nonwater_reference_pixels":int(stable_nonwater_for_delta.sum()),
            "absolute_hh_change_quantiles_db":delta_thresholds,
            "selected_absolute_hh_change_cutoff_db":change_cutoff,
            "classification":"Low backscatter requires both HH and HV at or below their pooled Otsu thresholds. Potential new area additionally requires event water candidate, baseline water exclusion, and HH event-minus-baseline decrease at least the selected cutoff. Potential water loss uses the reverse HH increase.",
            "hh_only_alternative_area":hh_only_area,
        },
        "classification":{"classes":{str(k):v for k,v in CLASS_LABELS.items()},
                          "primary_strategy":"HH/HV-supported; HH-only alternative reported separately",
                          "water_mask_values":{"0":"unknown/invalid or outside requested AOI","1":"valid non-water candidate","2":"low-backscatter water candidate"},
                          "counts":class_stats,"areas":main_area,
                          "classification_counts_sum_to_total_pixels":expected_sum==total,
                          "hh_only_counts":hh_only_stats,
                          "unknown_reasons":["quality mask not valid","NoData/nonfinite","local incidence difference over tolerance","nonpositive Gamma0 for required log conversion"],
                          "outside_aoi_class":"7 in flood-classification.tif; outside-AOI cells are NoData in the water masks"},
        "threshold_sensitivity":{
            "tested_incidence_angle_tolerances_deg":list(ANGLE_TOLERANCES),
            "tested_speckle_filters":list(FILTERS),
            "tested_otsu_threshold_offsets_db":list(WATER_THRESHOLD_OFFSETS),
            "tested_hh_change_percentiles_on_stable_nonwater":list(CHANGE_PERCENTILES),
            "scenario_count":len(sensitivity),
            "result_path":"experiments/satellite/output/flood/analysis/threshold-sensitivity.json",
        },
        "outputs":{"raster_files":list(raster_outputs),"geojson":"potential-inundation.geojson",
                    "geojson_crs":"EPSG:4326","geojson_feature_count":geojson_features,
                    "preview":"flood-preview.png","analysis":"flood-analysis.json",
                    "threshold_sensitivity":"threshold-sensitivity.json"},
        "limitations":[
            "Otsu identifies statistical low/high backscatter partitions, not independently labeled water classes; EOS-04 HH/HV thresholds are exploratory.",
            "No independent reference flood extent or accuracy assessment is included.",
            "The AOI is not restricted to a validated floodplain or water boundary; dark surfaces may include permanent water, wet soil, radar shadow, or other low-return surfaces.",
            "Relative orbit and explicit beam/sub-swath identifiers are unavailable; repeat-cycle and incidence diagnostics support but do not prove identical acquisition geometry.",
            "A two-date backscatter decrease is not by itself proof of flood inundation or causal attribution.",
            "Persistent low-backscatter pixels are candidates between these two dates, not a validated permanent water inventory.",
            "The 3x3 median reduces local speckle but can suppress narrow channels and small inundation patches.",
            "Potential inundation area includes only observed, geometry-compatible pixels and is not extrapolated into unknown areas.",
        ],
        "execution_seconds":None,
    }
    sensitivity_payload={
        "method":"Cartesian sensitivity grid; diagnostic thresholds are not universal standards.",
        "scenarios":sensitivity,
    }
    (OUTPUT/"threshold-sensitivity.json").write_text(json.dumps(sensitivity_payload,indent=2,allow_nan=False)+"\n")
    metadata["execution_seconds"]=round(time.monotonic()-started,3)
    (OUTPUT/"flood-analysis.json").write_text(json.dumps(metadata,indent=2,allow_nan=False)+"\n")
    return metadata


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--incidence-tolerance",type=float,default=2.0,choices=ANGLE_TOLERANCES)
    parser.add_argument("--speckle-filter",choices=FILTERS,default="median3-db")
    parser.add_argument("--water-threshold-offset-db",type=float,default=0.0,choices=WATER_THRESHOLD_OFFSETS)
    parser.add_argument("--change-percentile",type=float,default=95.0,choices=CHANGE_PERCENTILES)
    args=parser.parse_args()
    print(json.dumps(analyze(args.incidence_tolerance,args.speckle_filter,
                             args.water_threshold_offset_db,args.change_percentile),indent=2,allow_nan=False))


if __name__=="__main__":
    main()
