#!/usr/bin/env python3
"""Compare the saved EOS-04 flood candidate mask with a GFM reference window."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
import requests
from rasterio.features import geometry_mask
from rasterio.warp import reproject, transform_bounds, transform_geom
from rasterio.enums import Resampling
from rasterio.windows import Window, from_bounds
from shapely.geometry import box, shape


AOI = [94.85, 27.35, 94.98, 27.50]
STAC = "https://stac.eodc.eu/api/v1"
COLLECTION = "GFM"
SEARCH_START = "2024-06-24T00:00:00Z"
SEARCH_END = "2024-07-02T00:00:00Z"
EVENT_DATETIME = "2024-06-25T23:37:50Z"
CLASSIFICATION = Path("experiments/satellite/output/flood/analysis/flood-classification.tif")
OUTPUT = Path("experiments/satellite/output/flood/reference-assessment")
OUTPUT.mkdir(parents=True, exist_ok=True)


def _aoi_polygon():
    west, south, east, north = AOI
    return {"type": "Polygon", "coordinates": [[[west, south], [east, south],
            [east, north], [west, north], [west, south]]]}


def _metrics(reference: np.ndarray, prediction: np.ndarray, common: np.ndarray,
             aoi_pixels: int, pixel_area_m2: float) -> dict:
    ref_flood = reference == 1
    pred_flood = prediction == 3
    tp = int(np.count_nonzero(common & ref_flood & pred_flood))
    fp = int(np.count_nonzero(common & ~ref_flood & pred_flood))
    fn = int(np.count_nonzero(common & ref_flood & ~pred_flood))
    tn = int(np.count_nonzero(common & ~ref_flood & ~pred_flood))
    precision = tp / float(tp + fp) if tp + fp else 0.0
    recall = tp / float(tp + fn) if tp + fn else 0.0
    f1 = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
    iou = tp / float(tp + fp + fn) if tp + fp + fn else 0.0
    ref_area = int(np.count_nonzero(common & ref_flood)) * pixel_area_m2
    pred_area = int(np.count_nonzero(common & pred_flood)) * pixel_area_m2
    return {
        "aoi_pixels": int(aoi_pixels), "common_valid_pixels": int(common.sum()),
        "common_valid_coverage_percent_of_aoi": 100.0 * float(common.sum()) / aoi_pixels if aoi_pixels else 0.0,
        "confusion_counts": {"true_positive": tp, "false_positive": fp,
                             "false_negative": fn, "true_negative": tn},
        "precision": precision, "recall": recall, "f1_score": f1, "intersection_over_union": iou,
        "reference_flood_pixels": int(np.count_nonzero(common & ref_flood)),
        "prediction_flood_pixels": int(np.count_nonzero(common & pred_flood)),
        "pixel_area_m2": pixel_area_m2,
        "reference_flood_area_m2": ref_area, "prediction_flood_area_m2": pred_area,
        "signed_area_difference_prediction_minus_reference_m2": pred_area - ref_area,
        "absolute_area_disagreement_m2": abs(pred_area - ref_area),
        "area_disagreement_percent_of_reference": (100.0 * abs(pred_area - ref_area) / ref_area
                                                   if ref_area else None),
    }


def run() -> dict:
    response = requests.get(STAC + "/search", params={
        "collections": COLLECTION, "bbox": ",".join(map(str, AOI)),
        "datetime": SEARCH_START + "/" + SEARCH_END, "limit": 100,
    }, timeout=45)
    response.raise_for_status()
    items = response.json().get("features", [])
    aoi_box = box(*AOI)
    candidates = []
    for item in items:
        geometry = shape(item["geometry"]) if item.get("geometry") else None
        if geometry is None or not geometry.intersects(aoi_box):
            continue
        stamp = item.get("properties", {}).get("datetime")
        if not stamp:
            continue
        asset = item.get("assets", {}).get("ensemble_flood_extent")
        if asset:
            candidates.append((abs((datetime.fromisoformat(stamp.replace("Z", "+00:00")) -
                                    datetime.fromisoformat(EVENT_DATETIME.replace("Z", "+00:00"))).total_seconds()),
                               stamp, item, asset))
    if not candidates:
        raise RuntimeError("No GFM ensemble flood extent items intersect the AOI and time window")

    selected = []
    for _, stamp, item, asset in candidates:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                          CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff"):
            with rasterio.open(asset["href"]) as reference_ds:
                bounds = transform_bounds("EPSG:4326", reference_ds.crs, *AOI, densify_pts=21)
                raw_window = from_bounds(*bounds, transform=reference_ds.transform).round_offsets().round_lengths()
                col0, row0 = max(0, int(raw_window.col_off)), max(0, int(raw_window.row_off))
                col1 = min(reference_ds.width, int(raw_window.col_off + raw_window.width))
                row1 = min(reference_ds.height, int(raw_window.row_off + raw_window.height))
                window = Window(col0, row0, max(0, col1 - col0), max(0, row1 - row0))
                reference = reference_ds.read(1, window=window)
                source_valid = reference_ds.read_masks(1, window=window) > 0
                reference[~source_valid] = 255
                transform = reference_ds.window_transform(window)
                inside_aoi = geometry_mask(
                    [transform_geom("EPSG:4326", reference_ds.crs, _aoi_polygon())],
                    out_shape=reference.shape, transform=transform, invert=True, all_touched=False,
                )
                inside_count = int(inside_aoi.sum())
                reference[~inside_aoi] = 255
                valid_count = int(np.count_nonzero((reference == 0) | (reference == 1)))
                selected.append({"stamp": stamp, "item": item, "asset": asset,
                                 "reference": reference.copy(), "inside_aoi": inside_aoi,
                                 "transform": transform, "crs": reference_ds.crs,
                                 "profile": reference_ds.profile.copy(),
                                 "valid_count": valid_count, "inside_count": inside_count,
                                 "resolution": list(reference_ds.res),
                                 "source_shape": [reference_ds.height, reference_ds.width],
                                 "source_nodata": reference_ds.nodata,
                                 "source_window": window})
    selected = [record for record in selected if record["valid_count"] > 0]
    if not selected:
        raise RuntimeError("No GFM flood-extent asset has valid raster observations in AOI")
    event_dt = datetime.fromisoformat(EVENT_DATETIME.replace("Z", "+00:00"))
    post_event = [record for record in selected if datetime.fromisoformat(
        record["stamp"].replace("Z", "+00:00")) > event_dt]
    if post_event:
        selected = post_event
    selected.sort(key=lambda record: (
        abs((datetime.fromisoformat(record["stamp"].replace("Z", "+00:00")) - event_dt).total_seconds()),
        -record["valid_count"],
    ))
    reference_record = selected[0]
    reference = reference_record["reference"]
    inside = reference_record["inside_aoi"]
    transform = reference_record["transform"]
    crs = reference_record["crs"]

    with rasterio.open(CLASSIFICATION) as prediction_ds:
        prediction = np.zeros(reference.shape, dtype=np.uint8)
        reproject(source=rasterio.band(prediction_ds, 1), destination=prediction,
                  src_transform=prediction_ds.transform, src_crs=prediction_ds.crs,
                  dst_transform=transform, dst_crs=crs, resampling=Resampling.nearest,
                  init_dest_nodata=False)

    # Compare only resolved EOS-04 states: class 3 is positive; 1, 2, and 4 are negative.
    eos_resolved = np.isin(prediction, [1, 2, 3, 4])
    reference_valid = np.isin(reference, [0, 1])
    common = inside & eos_resolved & reference_valid
    pixel_area = abs(transform.a * transform.e - transform.b * transform.d)
    metrics = _metrics(reference, prediction, common, int(inside.sum()), float(pixel_area))

    aligned_prediction = np.full(reference.shape, 255, dtype=np.uint8)
    aligned_prediction[common] = (prediction[common] == 3).astype(np.uint8)
    output_profile = reference_record["profile"].copy()
    output_profile.update(driver="GTiff", count=1, width=reference.shape[1], height=reference.shape[0],
                          transform=transform, dtype="uint8", nodata=255,
                          compress="deflate", tiled=False)
    with rasterio.open(OUTPUT / "gfm-reference-flood-extent.tif", "w", **output_profile) as ds:
        ds.write(reference.astype(np.uint8), 1)
    with rasterio.open(OUTPUT / "eos04-potential-new-inundation-aligned.tif", "w", **output_profile) as ds:
        ds.write(aligned_prediction, 1)

    stamp = reference_record["stamp"]
    event_time = datetime.fromisoformat(EVENT_DATETIME.replace("Z", "+00:00"))
    reference_time = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    result = {
        "status": "independent_satellite_product_comparison_not_ground_truth",
        "aoi_bbox_epsg4326": AOI,
        "eos04": {"scene_id": "E04_SAR_MRS_25JUN2024_177233750989_13047_STUC00ZTD_16870_6_DH_D_R_N27672_E095655",
                  "datetime": EVENT_DATETIME, "prediction_definition": "Flood positive = EOS-04 class 3 potential newly inundated; resolved negatives = classes 1, 2, and 4; classes 0, 5, 6, 7 excluded."},
        "reference": {"provider": "Copernicus EMS Global Flood Monitoring (GFM), EODC STAC",
                      "collection": COLLECTION, "item_id": reference_record["item"]["id"],
                      "datetime": stamp, "date_difference_days": (reference_time.date()-event_time.date()).days,
                      "time_difference_hours": (reference_time-event_time).total_seconds()/3600.0,
                      "asset_key": "ensemble_flood_extent", "asset_type": reference_record["asset"]["type"],
                      "native_resolution_m": reference_record["resolution"],
                      "crs": crs.to_string(), "nodata": reference_record["source_nodata"],
                      "pixel_codes": {"0": "no flood", "1": "flood", "255": "no data"},
                      "method": "Copernicus GFM ensemble combining LIST, DLR, and TU Wien Sentinel-1 SAR flood classifiers; output excludes reference-water areas and selected unreliable surfaces."},
        "analysis_grid": {"width": int(reference.shape[1]), "height": int(reference.shape[0]),
                          "crs": crs.to_string(), "transform": list(transform),
                          "pixel_area_m2": float(pixel_area), "aoi_rasterization": "pixel centers in AOI"},
        "validation_policy": {"common_region": "AOI pixel centers with valid GFM 0/1 and resolved EOS-04 states",
                              "excluded_eos04_classes": [0, 5, 6, 7],
                              "area_disagreement": "absolute area difference over the common valid region",
                              "temporal_limitation": "GFM observation is 5.5 days after the EOS-04 event; flood extent can change during this interval.",
                              "reference_uncertainty": "GFM is an independent satellite-derived algorithm product, not ground truth; its own commission and omission errors are possible."},
        "metrics": metrics,
        "license_assessment": {"cems_terms": "The CEMS early-warning terms permit free access, reproduction, distribution, communication, adaptation, and combination, with source attribution; required notice: Generated using Copernicus Emergency Management Service information 2024.",
                               "catalogue_license_field": "The STAC collection returned license=other and its browser labels the collection proprietary; this conflicts with the CEMS terms and must be resolved before redistributing the raw GFM raster.",
                               "raw_reference_redistributed": False},
        "outputs": [str(OUTPUT / "gfm-reference-flood-extent.tif"),
                    str(OUTPUT / "eos04-potential-new-inundation-aligned.tif")],
        "bounded_search": {"start": SEARCH_START, "end": SEARCH_END,
                           "items_with_aoi_tile": len(items),
                           "same_date_scene_items": len(selected),
                           "same_date_items_with_valid_aoi_pixels": sum(1 for record in selected if record["valid_count"] > 0)},
        "redistribution_attribution": "Generated using Copernicus Emergency Management Service information 2024.",
    }
    (OUTPUT / "assessment.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return result


if __name__ == "__main__":
    run()
