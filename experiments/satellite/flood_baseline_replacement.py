#!/usr/bin/env python3
"""Acquire a geometry-compatible EOS-04 baseline without replacing prior outputs."""

from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling

from bhoonidhi_client import BhoonidhiClient
from flood_raster_acquisition import (
    AOI_WGS84, COLLECTION, NO_DATA, _calibrate_gamma0, _normalize_lia, _find_member, _read_aoi,
    _reproject_to_reference, _stats, _write_raster,
)


ASSESSMENT = Path("experiments/satellite/output/flood/geometry-assessment.json")
OUTPUT_DIR = Path("experiments/satellite/output/flood/rasters")
EVENT_ID = "E04_SAR_MRS_25JUN2024_177233750989_13047_STUC00ZTD_16870_6_DH_D_R_N27672_E095655"
BASELINE_ID = "E04_SAR_MRS_22MAY2024_143233755667_12533_STUC00ZTD_16054_6_DH_D_R_N27672_E095662"
OUT_PREFIX = "replacement-20240522"


def _find_candidate(assessment: dict) -> dict:
    for candidate in assessment["candidates"]:
        if candidate["scene_id"] == BASELINE_ID:
            return candidate
    raise ValueError("selected May 22 candidate is absent from geometry assessment")


def acquire() -> dict:
    started = time.monotonic()
    assessment = json.loads(ASSESSMENT.read_text())
    candidate = _find_candidate(assessment)
    product_meta = candidate["band_metadata"]
    with rasterio.open(OUTPUT_DIR / "event-lia.tif") as event_ds:
        reference_profile = event_ds.profile.copy()
        reference_profile.update(width=event_ds.width, height=event_ds.height)
        reference = {
            "width": event_ds.width, "height": event_ds.height,
            "crs": str(event_ds.crs), "transform": list(event_ds.transform),
            "resolution": list(event_ds.res),
        }
    if not all(candidate["metadata_checks"].values()):
        raise ValueError("selected baseline does not meet product geometry checks")

    client = BhoonidhiClient()
    try:
        auth_status = client.authenticate()
        archive_size = int(candidate["archive_size_bytes"])
        _, infos = client.zip_inventory(BASELINE_ID, archive_size)
        acquisitions = {}
        temp_root = tempfile.TemporaryDirectory(prefix="civiclens-eos04-replacement-")
        try:
            temp_dir = Path(temp_root.name)
            mask_info = _find_member(infos, "_mask.tif")
            mask_path = temp_dir / "source-mask.tif"
            mask_transfer = client.extract_member_to_path(BASELINE_ID, mask_info, mask_path, archive_size)
            mask = _read_aoi(mask_path)
            mask_path.unlink()

            lia_info = _find_member(infos, "_lia.tif")
            lia_path = temp_dir / "source-lia.tif"
            lia_transfer = client.extract_member_to_path(BASELINE_ID, lia_info, lia_path, archive_size)
            lia = _read_aoi(lia_path)
            lia_path.unlink()
            lia_values = _normalize_lia(lia["array"], valid=lia["mask"],
                                        source_nodata=lia["nodata"])
            lia_aligned = _reproject_to_reference(
                lia_values, lia["profile"], reference_profile,
                resampling=Resampling.bilinear, src_nodata=NO_DATA, dst_nodata=NO_DATA,
            ).astype(np.float32, copy=False)

            calibrated = {}
            source_summaries = {}
            for polarization in ("HH", "HV"):
                key = "Calibration_Constant_Gamma0_" + polarization
                noise_key = "Image_Noise_Bias_" + polarization
                k_db = float(product_meta[key])
                noise_bias = float(product_meta[noise_key])
                member = _find_member(infos, "/scene_{}/imagery_{}.tif".format(polarization, polarization))
                source_path = temp_dir / (polarization.lower() + "-source.tif")
                transfer = client.extract_member_to_path(BASELINE_ID, member, source_path, archive_size)
                source = _read_aoi(source_path)
                source_path.unlink()
                if source["dtype"] != "uint16" or source["nodata"] != 0:
                    raise ValueError("unexpected baseline {} type or NoData".format(polarization))
                if source["source"]["crs"] != reference["crs"] or any(abs(v-18.0)>1e-6 for v in source["source"]["resolution"]):
                    raise ValueError("baseline {} source grid is not native 18 m EPSG:32646".format(polarization))
                source_mask = _reproject_to_reference(
                    mask["array"].astype(np.uint16), mask["profile"], source["profile"],
                    resampling=Resampling.nearest, src_nodata=None, dst_nodata=0,
                ).astype(np.uint16, copy=False)
                raw = source["array"]
                valid = source["mask"] & (raw != source["nodata"]) & (source_mask == 128)
                gamma = _calibrate_gamma0(raw, noise_bias, k_db, valid=valid,
                                          source_nodata=source["nodata"])
                aligned = _reproject_to_reference(
                    gamma, source["profile"], reference_profile,
                    resampling=Resampling.bilinear, src_nodata=NO_DATA, dst_nodata=NO_DATA,
                ).astype(np.float32, copy=False)
                calibrated[polarization.lower()] = aligned
                valid_aligned = np.isfinite(aligned) & (aligned != NO_DATA)
                source_summaries[polarization.lower()] = {
                    "member": member.filename, "source_raster": source["source"],
                    "calibration_constant_gamma0_db": k_db,
                    "image_noise_bias": noise_bias,
                    "statistics": _stats(aligned, valid_aligned),
                    "compressed_member_bytes": transfer["compressed_bytes"],
                    "range_transfer_bytes": transfer["range_transfer_bytes"],
                    "range_http_status": transfer["range_http_status"],
                }
            mask_aligned = _reproject_to_reference(
                mask["array"].astype(np.uint16), mask["profile"], reference_profile,
                resampling=Resampling.nearest, src_nodata=None, dst_nodata=0,
            ).astype(np.uint16, copy=False)
            acquisitions = {
                "mask": {"member": mask_info.filename, "source_raster": mask["source"],
                         "compressed_member_bytes": mask_transfer["compressed_bytes"],
                         "range_transfer_bytes": mask_transfer["range_transfer_bytes"],
                         "range_http_status": mask_transfer["range_http_status"]},
                "lia": {"member": lia_info.filename, "source_raster": lia["source"],
                        "compressed_member_bytes": lia_transfer["compressed_bytes"],
                        "range_transfer_bytes": lia_transfer["range_transfer_bytes"],
                        "range_http_status": lia_transfer["range_http_status"]},
            }
        finally:
            temp_root.cleanup()

        event_arrays = {}
        for band in ("hh", "hv"):
            with rasterio.open(OUTPUT_DIR / ("event-" + band + ".tif")) as ds:
                event_arrays[band] = ds.read(1)
        with rasterio.open(OUTPUT_DIR / "event-quality-mask.tif") as ds:
            event_mask = ds.read(1)
        common = (mask_aligned == 128) & (event_mask == 128)
        common &= np.isfinite(lia_aligned) & (lia_aligned != NO_DATA)
        for band in ("hh", "hv"):
            common &= np.isfinite(calibrated[band]) & (calibrated[band] != NO_DATA)
            common &= np.isfinite(event_arrays[band]) & (event_arrays[band] != NO_DATA)

        for band in ("hh", "hv"):
            _write_raster(OUTPUT_DIR / (OUT_PREFIX + "-" + band + ".tif"), calibrated[band],
                          reference_profile, dtype="float32", nodata=NO_DATA)
        _write_raster(OUTPUT_DIR / (OUT_PREFIX + "-quality-mask.tif"), mask_aligned,
                      reference_profile, dtype="uint16", nodata=None)
        _write_raster(OUTPUT_DIR / (OUT_PREFIX + "-lia.tif"), lia_aligned,
                      reference_profile, dtype="float32", nodata=NO_DATA)

        result = {
            "provider": "ISRO/NRSC Bhoonidhi", "collection": COLLECTION,
            "baseline_scene_id": BASELINE_ID, "baseline_datetime": candidate["datetime"],
            "event_scene_id": EVENT_ID, "event_datetime": "2024-06-25T23:37:50Z",
            "aoi_bbox_epsg4326": AOI_WGS84,
            "authentication_http_status": auth_status,
            "catalogue_candidate": candidate["catalogue_properties"],
            "product_metadata": product_meta,
            "metadata_checks": candidate["metadata_checks"],
            "geometry_assessment": {
                "event_product_metadata": assessment["event_product_metadata"],
                "relative_orbit_field_available": assessment["relative_orbit_metadata_available"],
                "repeat_cycle_diagnostic": next(
                    item for item in assessment["orbit_repeat_diagnostic"]["candidate_checks"]
                    if item["scene_id"] == BASELINE_ID
                ),
                "interpretation": assessment["orbit_repeat_diagnostic"]["interpretation"],
                "beam_and_subswath_limitation": "BeamNumber1..8 are -9999 and no sub-swath identifier was present.",
            },
            "calibration": {
                "formula": "Gamma0_linear = (DN^2 - IMAGE_NOISE_BIAS_pol) / 10^(Calibration_Constant_Gamma0_pol_dB / 10)",
                "source_representation": "EOS-04 Level-2B Gamma0 DN",
                "units": "linear Gamma0 (dimensionless)",
                "resampling": "calibrate before bilinear continuous-data alignment; quality mask nearest-neighbour",
                "polarizations": source_summaries,
            },
            "acquired_members": acquisitions,
            "analysis_grid": reference,
            "quality_mask_class_counts": {str(int(k)): int(v) for k,v in zip(*np.unique(mask_aligned, return_counts=True))},
            "common_valid_coverage_with_event": {
                "valid_pixels": int(common.sum()), "total_pixels": int(common.size),
                "invalid_pixels": int(common.size-common.sum()),
                "coverage_percent": float(100.0*common.sum()/common.size),
            },
            "common_valid_incidence_angle_difference_deg": _angle_stats(lia_aligned, event_angles(), common),
            "execution_seconds": round(time.monotonic()-started, 3),
            "output_files": [str(OUTPUT_DIR/(OUT_PREFIX+suffix)) for suffix in (
                "-hh.tif", "-hv.tif", "-quality-mask.tif", "-lia.tif")],
        }
        result["output_files"].append(str(OUTPUT_DIR/(OUT_PREFIX+"-metadata.json")))
        result["downloaded_member_payload_bytes"] = int(
            acquisitions["mask"]["compressed_member_bytes"] + acquisitions["lia"]["compressed_member_bytes"]
            + sum(v["compressed_member_bytes"] for v in source_summaries.values())
        )
        # Client accounting includes every ZIP-directory and member range request.
        result["http_range_transfer_bytes"] = int(client.range_bytes_downloaded)
        (OUTPUT_DIR/(OUT_PREFIX+"-metadata.json")).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        print(json.dumps(result,indent=2,allow_nan=False))
        return result
    finally:
        client.close()


def event_angles() -> np.ndarray:
    with rasterio.open(OUTPUT_DIR / "event-lia.tif") as ds:
        return ds.read(1).astype(np.float32)


def _angle_stats(baseline: np.ndarray, event: np.ndarray, common: np.ndarray) -> dict:
    signed=(baseline[common].astype(np.float64)-event[common].astype(np.float64))
    absolute=np.abs(signed)
    if not absolute.size:
        return {"common_valid_pixels":0}
    return {
        "common_valid_pixels":int(absolute.size),
        "mean_signed_difference_deg":float(signed.mean()),
        "mean_absolute_difference_deg":float(absolute.mean()),
        "median_absolute_difference_deg":float(np.median(absolute)),
        "p95_absolute_difference_deg":float(np.percentile(absolute,95)),
        "maximum_absolute_difference_deg":float(absolute.max()),
        "within_1_degree_percent":float(100.0*np.count_nonzero(absolute<=1.0)/absolute.size),
        "within_2_degrees_percent":float(100.0*np.count_nonzero(absolute<=2.0)/absolute.size),
        "within_3_degrees_percent":float(100.0*np.count_nonzero(absolute<=3.0)/absolute.size),
    }


if __name__ == "__main__":
    acquire()
