#!/usr/bin/env python3
"""Compare candidate EOS-04 MRS incidence-angle rasters to the saved event grid."""

from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling

from bhoonidhi_client import BhoonidhiClient, COLLECTION
from flood_raster_acquisition import (
    NO_DATA, _find_member, _parse_band_meta, _read_aoi, _reproject_to_reference,
)


CATALOGUE = Path("experiments/satellite/output/flood/geometry-baseline-candidates.json")
OUTPUT = Path("experiments/satellite/output/flood/geometry-assessment.json")
RASTER_DIR = Path("experiments/satellite/output/flood/rasters")
EVENT_ID = "E04_SAR_MRS_25JUN2024_177233750989_13047_STUC00ZTD_16870_6_DH_D_R_N27672_E095655"
EVENT_DATE = "2024-06-25T23:37:50Z"
CANDIDATE_DATES = {"2024-05-22", "2024-05-05"}
METADATA_TERMS = (
    "orbit", "beam", "swath", "mode", "pol", "node", "orientation",
    "incidence", "rtc", "calibration_constant_gamma0", "image_noise_bias",
)


def _angle_metrics(candidate: np.ndarray, event: np.ndarray, event_valid: np.ndarray) -> dict:
    valid = (
        event_valid & np.isfinite(candidate) & np.isfinite(event)
        & (candidate != NO_DATA) & (event != NO_DATA)
    )
    signed = (candidate[valid].astype(np.float64) - event[valid].astype(np.float64))
    absolute = np.abs(signed)
    if absolute.size == 0:
        return {"common_valid_pixels": 0, "coverage_percent": 0.0}
    return {
        "common_valid_pixels": int(absolute.size),
        "coverage_percent": float(100.0 * absolute.size / event.size),
        "mean_signed_difference_deg": float(signed.mean()),
        "mean_absolute_difference_deg": float(absolute.mean()),
        "median_absolute_difference_deg": float(np.median(absolute)),
        "p95_absolute_difference_deg": float(np.percentile(absolute, 95)),
        "maximum_absolute_difference_deg": float(absolute.max()),
        "within_1_degree_percent": float(100.0 * np.count_nonzero(absolute <= 1.0) / absolute.size),
        "within_2_degrees_percent": float(100.0 * np.count_nonzero(absolute <= 2.0) / absolute.size),
        "within_3_degrees_percent": float(100.0 * np.count_nonzero(absolute <= 3.0) / absolute.size),
    }


def main() -> dict:
    start = time.monotonic()
    catalogue = json.loads(CATALOGUE.read_text())
    event_path = RASTER_DIR / "event-lia.tif"
    event_mask_path = RASTER_DIR / "event-quality-mask.tif"
    with rasterio.open(event_path) as ds:
        event_angle = ds.read(1).astype(np.float32)
        reference_profile = ds.profile.copy()
        event_grid = {
            "width": ds.width, "height": ds.height, "crs": str(ds.crs),
            "transform": list(ds.transform), "resolution": list(ds.res),
        }
    with rasterio.open(event_mask_path) as ds:
        event_quality = ds.read(1)
    event_valid = (event_quality == 128) & np.isfinite(event_angle) & (event_angle != NO_DATA)

    selected = []
    for candidate_date, result in catalogue["windows"].items():
        if candidate_date not in CANDIDATE_DATES:
            continue
        for feature in result.get("features", []):
            if feature.get("properties", {}).get("Online") == "Y":
                selected.append(feature)

    output = {
        "provider": "ISRO/NRSC Bhoonidhi", "collection": COLLECTION,
        "aoi_bbox_epsg4326": catalogue["bbox"],
        "event_scene_id": EVENT_ID, "event_datetime": EVENT_DATE,
        "event_grid": event_grid,
        "candidate_source": str(CATALOGUE),
        "comparison": "Candidate LIA bilinearly aligned to saved event analysis grid; finite candidate/event LIA and event quality class 128 used.",
        "thresholds_are_exploratory_diagnostics": True,
        "candidates": [],
    }

    client = BhoonidhiClient()
    try:
        output["authentication_http_status"] = client.authenticate()
        for candidate in selected:
            scene_id = candidate["id"]
            properties = candidate.get("properties", {})
            print("Inspecting metadata and LIA for", scene_id, flush=True)
            archive_size, infos = client.zip_inventory(scene_id)
            metadata_info = _find_member(infos, "/BAND_META.txt")
            metadata_text = client.member_bytes(scene_id, metadata_info, archive_size).decode("utf-8", "replace")
            band_meta = _parse_band_meta(metadata_text)
            lia_info = _find_member(infos, "_lia.tif")
            with tempfile.TemporaryDirectory(prefix="civiclens-eos04-lia-") as temporary:
                source_path = Path(temporary) / "candidate-lia.tif"
                transfer = client.extract_member_to_path(scene_id, lia_info, source_path, archive_size)
                source = _read_aoi(source_path)
            source_angle = source["array"].astype(np.float32)
            if source["nodata"] is not None:
                source_angle[source_angle == source["nodata"]] = NO_DATA
            source_angle[~source["mask"]] = NO_DATA
            aligned = _reproject_to_reference(
                source_angle, source["profile"], reference_profile,
                resampling=Resampling.bilinear, src_nodata=NO_DATA, dst_nodata=NO_DATA,
            ).astype(np.float32, copy=False)
            relevant_meta = {
                key: value for key, value in band_meta.items()
                if any(term in key.lower() for term in METADATA_TERMS)
            }
            metadata_checks = {
                "mode_mrs": band_meta.get("ImagingMode") == "MRS",
                "hh_hv_confirmed": {band_meta.get("TxRxPol1"), band_meta.get("TxRxPol2")} == {"HH", "HV"},
                "descending": band_meta.get("Node") == "DESCENDING",
                "right_looking": (band_meta.get("SensorOrientation") or "").upper() in {"RIGHT", "R"},
                "rtc_applied": band_meta.get("RTC_Apply_Flag") == "1",
            }
            record = {
                "scene_id": scene_id, "datetime": candidate.get("datetime"),
                "catalogue_properties": properties,
                "footprint_bbox": candidate.get("bbox"),
                "archive_size_bytes": archive_size,
                "band_metadata": relevant_meta,
                "metadata_checks": metadata_checks,
                "incidence_angle_raster_member": lia_info.filename,
                "incidence_angle_source_raster": source["source"],
                "incidence_angle_comparison": _angle_metrics(aligned, event_angle, event_valid),
                "incidence_angle_member_compressed_bytes": transfer["compressed_bytes"],
                "incidence_angle_member_range_bytes": transfer["range_transfer_bytes"],
                "incidence_angle_member_http_status": transfer["range_http_status"],
                "quality_mask_member_downloaded": False,
                "hh_hv_members_downloaded": False,
            }
            output["candidates"].append(record)
            print(json.dumps(record, separators=(",", ":")), flush=True)
    finally:
        client.close()

    output["execution_seconds"] = round(time.monotonic() - start, 3)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")
    print("assessment_output:", OUTPUT)
    print("execution_seconds:", output["execution_seconds"])
    return output


if __name__ == "__main__":
    main()
