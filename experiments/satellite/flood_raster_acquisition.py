#!/usr/bin/env python3
"""Acquire, calibrate and align a bounded EOS-04 MRS Level-2B AOI."""

from __future__ import annotations

import json
import math
import tempfile
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import rowcol
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import Window, from_bounds, transform as window_transform

from bhoonidhi_client import BhoonidhiClient


COLLECTION = "EOS-04_SAR-MRS_L2B"
AOI_WGS84 = [94.85, 27.35, 94.98, 27.50]
OUTPUT = Path("experiments/satellite/output/flood/rasters")
NO_DATA = -9999.0
ARCHIVE_SIZES = {
    "baseline": 1227492491,
    "event": 1209368984,
}


def _calibrate_gamma0(raw, noise_bias: float, calibration_constant_db: float,
                     valid=None, source_nodata=0, output_nodata: float = NO_DATA) -> np.ndarray:
    """Convert EOS-04 Gamma0 DN to linear power without clipping bias residuals."""
    raw_values = np.asarray(raw)
    if valid is None:
        valid_mask = np.isfinite(raw_values) & (raw_values != source_nodata)
    else:
        valid_mask = np.asarray(valid, dtype=bool) & np.isfinite(raw_values)
        if source_nodata is not None:
            valid_mask &= raw_values != source_nodata
    if valid_mask.shape != raw_values.shape:
        raise ValueError("calibration validity mask must match raster dimensions")
    k_linear = 10.0 ** (float(calibration_constant_db) / 10.0)
    calibrated = ((raw_values.astype(np.float64) ** 2 - float(noise_bias)) / k_linear).astype(np.float32)
    calibrated[~valid_mask] = output_nodata
    return calibrated


def _normalize_lia(values, valid=None, source_nodata=None, output_nodata: float = NO_DATA) -> np.ndarray:
    """Represent invalid or sentinel local incidence angles with output NoData."""
    angles = np.asarray(values, dtype=np.float32).copy()
    valid_mask = np.isfinite(angles)
    if valid is not None:
        supplied = np.asarray(valid, dtype=bool)
        if supplied.shape != angles.shape:
            raise ValueError("LIA validity mask must match raster dimensions")
        valid_mask &= supplied
    if source_nodata is not None:
        valid_mask &= angles != source_nodata
    angles[~valid_mask] = output_nodata
    return angles
SCENES = {
    "baseline": {
        "id": "E04_SAR_MRS_16JUN2024_168234328199_12911_STUC00ZTD_16658_6_DH_D_R_N27672_E094256",
        "datetime": "2024-06-16T23:43:28Z",
        "incidence_angle_scene_mean_deg": 37.78049,
    },
    "event": {
        "id": "E04_SAR_MRS_25JUN2024_177233750989_13047_STUC00ZTD_16870_6_DH_D_R_N27672_E095655",
        "datetime": "2024-06-25T23:37:50Z",
        "incidence_angle_scene_mean_deg": 37.79007,
    },
}


def _parse_band_meta(text: str) -> dict:
    result = {}
    for raw in text.splitlines():
        line = raw.split("//", 1)[0].strip()
        if "=" in line:
            key, value = line.split("=", 1)
            result[key.strip()] = value.strip()
    return result


def _find_member(infos, suffix: str):
    matches = [info for info in infos if info.filename.endswith(suffix)]
    if len(matches) != 1:
        raise ValueError("expected one ZIP member ending in {!r}; found {}".format(suffix, len(matches)))
    return matches[0]


def _aoi_window(ds) -> Window:
    bounds = transform_bounds("EPSG:4326", ds.crs, *AOI_WGS84, densify_pts=21)
    window = from_bounds(*bounds, transform=ds.transform)
    col0 = max(0, math.floor(window.col_off))
    row0 = max(0, math.floor(window.row_off))
    col1 = min(ds.width, math.ceil(window.col_off + window.width))
    row1 = min(ds.height, math.ceil(window.row_off + window.height))
    if col1 <= col0 or row1 <= row0:
        raise ValueError("AOI does not intersect source raster")
    return Window(col0, row0, col1 - col0, row1 - row0)


def _read_aoi(path: Path) -> dict:
    with rasterio.open(path) as ds:
        window = _aoi_window(ds)
        values = ds.read(1, window=window, masked=False)
        profile = ds.profile.copy()
        profile.update(
            width=int(window.width), height=int(window.height),
            transform=window_transform(window, ds.transform),
        )
        result = {
            "array": values,
            "profile": profile,
            "nodata": ds.nodata,
            "dtype": ds.dtypes[0],
            "mask": ds.read_masks(1, window=window) > 0,
            "source": {
                "width": ds.width, "height": ds.height, "count": ds.count,
                "crs": str(ds.crs), "transform": list(ds.transform),
                "resolution": list(ds.res), "dtype": ds.dtypes[0],
                "nodata": ds.nodata,
            },
        }
    return result


def _reproject_to_reference(array, source_profile, reference_profile, *, resampling, src_nodata, dst_nodata):
    if (array.shape == (reference_profile["height"], reference_profile["width"])
            and source_profile["crs"] == reference_profile["crs"]
            and source_profile["transform"] == reference_profile["transform"]):
        return array.copy()
    dtype = array.dtype
    destination = np.full(
        (reference_profile["height"], reference_profile["width"]), dst_nodata, dtype=dtype
    )
    reproject(
        source=array, destination=destination,
        src_transform=source_profile["transform"], src_crs=source_profile["crs"],
        src_nodata=src_nodata, dst_transform=reference_profile["transform"],
        dst_crs=reference_profile["crs"], dst_nodata=dst_nodata,
        resampling=resampling,
    )
    return destination


def _stats(array: np.ndarray, valid: np.ndarray, units: str = "linear Gamma0 (dimensionless)") -> dict:
    values = array[valid].astype(np.float64)
    if not values.size:
        return {"valid_pixels": 0, "invalid_pixels": int(array.size), "units": units}
    q = np.percentile(values, [5, 50, 95])
    return {
        "minimum": float(values.min()), "maximum": float(values.max()),
        "mean": float(values.mean()), "median": float(q[1]),
        "p05": float(q[0]), "p95": float(q[2]),
        "valid_pixels": int(values.size), "invalid_pixels": int(array.size - values.size),
        "units": units,
    }


def _write_raster(path: Path, array: np.ndarray, profile: dict, *, dtype: str, nodata):
    output_profile = profile.copy()
    output_profile.update(
        driver="GTiff", count=1, dtype=dtype, nodata=nodata,
        compress="deflate", tiled=True, blockxsize=256, blockysize=256,
    )
    with rasterio.open(path, "w", **output_profile) as ds:
        ds.write(array.astype(dtype, copy=False), 1)


def _member_info(client, inventories, label, suffix):
    return _find_member(inventories[label]["infos"], suffix)


def acquire(output_dir: Path = OUTPUT) -> dict:
    started = time.monotonic()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    client = BhoonidhiClient()
    record = {
        "provider": "ISRO/NRSC Bhoonidhi",
        "collection": COLLECTION,
        "event": "Assam 2024 floods; onset reported 2024-06-25",
        "aoi_bbox_epsg4326": AOI_WGS84,
        "acquisition": {"auth_http_status": None, "download_http_statuses": []},
        "observations": {},
    }
    try:
        record["acquisition"]["auth_http_status"] = client.authenticate()
        inventories = {}
        for label, scene in SCENES.items():
            print("Inspecting {} product ZIP directory".format(label), flush=True)
            size, infos = client.zip_inventory(scene["id"], ARCHIVE_SIZES[label])
            inventories[label] = {"size": size, "infos": infos}
            record["observations"][label] = {
                "scene_id": scene["id"], "datetime": scene["datetime"],
                "archive_size_bytes": size,
            }

        band_meta = {}
        for label, scene in SCENES.items():
            info = _member_info(client, inventories, label, "/BAND_META.txt")
            text = client.member_bytes(scene["id"], info, inventories[label]["size"]).decode("utf-8", "replace")
            band_meta[label] = _parse_band_meta(text)
            meta = band_meta[label]
            pols = {meta.get("TxRxPol1"), meta.get("TxRxPol2")}
            if pols != {"HH", "HV"}:
                raise ValueError("product polarization metadata does not confirm HH/HV")
            if meta.get("ImagingMode", "").strip() != "MRS" or meta.get("Node") != "DESCENDING":
                raise ValueError("scene mode/pass metadata is incompatible with selected pair")
            if meta.get("RTC_Apply_Flag") != "1":
                raise ValueError("RTC_Apply_Flag is not 1 for {}".format(label))
            record["observations"][label]["product_metadata"] = {
                key: meta.get(key) for key in (
                    "ImagingMode", "TxRxPol1", "TxRxPol2", "Node", "SensorOrientation",
                    "IncidenceAngle", "RTC_Apply_Flag", "ProcessingNode",
                )
            }
            record["observations"][label]["calibration"] = {
                pol: {
                    "gamma0_calibration_constant_db": float(meta["Calibration_Constant_Gamma0_" + pol]),
                    "image_noise_bias": float(meta["Image_Noise_Bias_" + pol]),
                } for pol in ("HH", "HV")
            }

        ref_profile = None
        aligned = {}
        source_summary = {}
        member_transfer_bytes = {}
        member_payload_bytes = {}
        temp_root = tempfile.TemporaryDirectory(prefix="civiclens-eos04-")
        try:
            temp_dir = Path(temp_root.name)
            for label, scene in SCENES.items():
                print("Acquiring {} HH/HV, mask and incidence-angle members".format(label), flush=True)
                mask_info = _member_info(client, inventories, label, "_mask.tif")
                lia_info = _member_info(client, inventories, label, "_lia.tif")
                mask_path = temp_dir / (label + "-mask-source.tif")
                lia_path = temp_dir / (label + "-lia-source.tif")
                result = client.extract_member_to_path(scene["id"], mask_info, mask_path, inventories[label]["size"])
                record["acquisition"]["download_http_statuses"].append(result["range_http_status"])
                member_transfer_bytes[label + "-mask"] = result["range_transfer_bytes"]
                member_payload_bytes[label + "-mask"] = result["compressed_bytes"]
                mask = _read_aoi(mask_path)
                mask_path.unlink()
                result = client.extract_member_to_path(scene["id"], lia_info, lia_path, inventories[label]["size"])
                record["acquisition"]["download_http_statuses"].append(result["range_http_status"])
                member_transfer_bytes[label + "-lia"] = result["range_transfer_bytes"]
                member_payload_bytes[label + "-lia"] = result["compressed_bytes"]
                lia = _read_aoi(lia_path)
                lia_path.unlink()

                scene_aligned = {}
                for pol in ("HH", "HV"):
                    suffix = "/scene_{}/imagery_{}.tif".format(pol, pol)
                    info = _member_info(client, inventories, label, suffix)
                    raw_path = temp_dir / (label + "-" + pol.lower() + "-source.tif")
                    result = client.extract_member_to_path(scene["id"], info, raw_path, inventories[label]["size"])
                    record["acquisition"]["download_http_statuses"].append(result["range_http_status"])
                    member_transfer_bytes[label + "-" + pol.lower()] = result["range_transfer_bytes"]
                    member_payload_bytes[label + "-" + pol.lower()] = result["compressed_bytes"]
                    source = _read_aoi(raw_path)
                    raw_path.unlink()
                    if source["dtype"] != "uint16" or source["nodata"] != 0:
                        raise ValueError("unexpected {} {} data type or NoData".format(label, pol))
                    if source["source"]["crs"] != "EPSG:32646" or any(abs(x - 18.0) > 1e-6 for x in source["source"]["resolution"]):
                        raise ValueError("unexpected {} {} CRS or pixel spacing".format(label, pol))

                    # Align the quality mask to this source band's crop before calibration.
                    source_mask = _reproject_to_reference(
                        mask["array"], mask["profile"], source["profile"],
                        resampling=Resampling.nearest, src_nodata=None, dst_nodata=0,
                    ).astype(np.uint16, copy=False)
                    raw = source["array"].astype(np.float64)
                    valid = source["mask"] & (raw != source["nodata"]) & (source_mask == 128)
                    calibration = record["observations"][label]["calibration"][pol]
                    # Level-2B values represent Gamma0; use the Gamma0-specific constant.
                    # The product specification also requires removal of IMAGE_NOISE_BIAS from DN^2.
                    gamma = _calibrate_gamma0(
                        raw, calibration["image_noise_bias"],
                        calibration["gamma0_calibration_constant_db"],
                        valid=valid, source_nodata=source["nodata"],
                    )

                    if label == "baseline" and pol == "HH":
                        ref_profile = source["profile"].copy()
                        ref_profile.update(width=gamma.shape[1], height=gamma.shape[0])
                        record["grid"] = {
                            "width": int(ref_profile["width"]), "height": int(ref_profile["height"]),
                            "crs": source["source"]["crs"], "transform": list(ref_profile["transform"]),
                            "resolution": source["source"]["resolution"],
                            "reference": "baseline HH native cropped grid",
                        }
                    if ref_profile is None:
                        raise RuntimeError("reference grid was not initialized")
                    gamma_ref = _reproject_to_reference(
                        gamma, source["profile"], ref_profile,
                        resampling=Resampling.bilinear, src_nodata=NO_DATA, dst_nodata=NO_DATA,
                    ).astype(np.float32, copy=False)
                    scene_aligned[pol.lower()] = gamma_ref
                    valid_ref = np.isfinite(gamma_ref) & (gamma_ref != NO_DATA)
                    source_summary[label + "-" + pol.lower()] = {
                        "source": source["source"],
                        "calibration": calibration,
                        "statistics": _stats(gamma_ref, valid_ref),
                        "member_compressed_bytes": result["compressed_bytes"],
                    }

                mask_ref = _reproject_to_reference(
                    mask["array"].astype(np.uint16), mask["profile"], ref_profile,
                    resampling=Resampling.nearest, src_nodata=None, dst_nodata=0,
                ).astype(np.uint16, copy=False)
                lia_values = lia["array"].astype(np.float32)
                # The source LIA layer uses -2 as NoData. Translate it before
                # the same-grid fast path, which otherwise bypasses GDAL's nodata handling.
                if lia["nodata"] is not None:
                    lia_values[lia_values == lia["nodata"]] = NO_DATA
                lia_ref = _reproject_to_reference(
                    lia_values, lia["profile"], ref_profile,
                    resampling=Resampling.bilinear, src_nodata=NO_DATA, dst_nodata=NO_DATA,
                ).astype(np.float32, copy=False)
                scene_aligned["quality_mask"] = mask_ref
                scene_aligned["lia"] = lia_ref
                aligned[label] = scene_aligned
                record["observations"][label]["source_member_metadata"] = {
                    "mask": mask["source"], "incidence_angle": lia["source"],
                    "quality_mask_counts": {str(int(k)): int(v) for k, v in zip(*np.unique(mask_ref, return_counts=True))},
                    "incidence_angle_statistics_deg": _stats(
                        lia_ref, (mask_ref == 128) & (lia_ref != NO_DATA), units="degrees",
                    ),
                }
        finally:
            temp_root.cleanup()

        base_valid = (aligned["baseline"]["quality_mask"] == 128)
        event_valid = (aligned["event"]["quality_mask"] == 128)
        common = base_valid & event_valid
        for pol in ("hh", "hv"):
            common &= aligned["baseline"][pol] != NO_DATA
            common &= aligned["event"][pol] != NO_DATA
        total = int(common.size)
        record["common_valid_coverage"] = {
            "valid_pixels": int(common.sum()), "total_grid_pixels": total,
            "invalid_pixels": total - int(common.sum()),
            "coverage_percent": float(100.0 * common.sum() / total) if total else 0.0,
        }
        common_lia_stats = {}
        for label in SCENES:
            lia_values = aligned[label]["lia"]
            common_lia_valid = common & np.isfinite(lia_values) & (lia_values != NO_DATA)
            common_lia_stats[label] = _stats(lia_values, common_lia_valid, units="degrees")
        record["common_valid_incidence_angle_statistics_deg"] = common_lia_stats
        record["observations"]["baseline"]["aligned_statistics"] = {
            pol: _stats(aligned["baseline"][pol], base_valid & (aligned["baseline"][pol] != NO_DATA))
            for pol in ("hh", "hv")
        }
        record["observations"]["event"]["aligned_statistics"] = {
            pol: _stats(aligned["event"][pol], event_valid & (aligned["event"][pol] != NO_DATA))
            for pol in ("hh", "hv")
        }
        record["source_rasters"] = source_summary
        for label in SCENES:
            for pol in ("hh", "hv"):
                _write_raster(output_dir / (label + "-" + pol + ".tif"), aligned[label][pol], ref_profile,
                              dtype="float32", nodata=NO_DATA)
            _write_raster(output_dir / (label + "-quality-mask.tif"), aligned[label]["quality_mask"],
                          ref_profile, dtype="uint16", nodata=None)
            _write_raster(output_dir / (label + "-lia.tif"), aligned[label]["lia"], ref_profile,
                          dtype="float32", nodata=NO_DATA)

        record["calibration_method"] = {
            "source_representation": "Level-2B Gamma0 DN",
            "formula": "Gamma0_linear = (DN^2 - IMAGE_NOISE_BIAS_pol) / 10^(Calibration_Constant_Gamma0_pol_dB / 10)",
            "resampling": "Calibrate before alignment; bilinear for continuous linear Gamma0 and LIA; nearest for categorical quality mask",
            "invalid_policy": "Preserve source NoData=0 and include only product mask class 128 in calibrated rasters; retain mask classes separately",
            "units": "linear Gamma0 (dimensionless); calibration constants in dB",
        }
        record["compatibility"] = {
            "same_collection": True, "mode": "MRS", "polarizations": ["HH", "HV"],
            "pass_direction": "descending", "look_direction": "right",
            "relative_orbit": "not available in catalogue/product metadata inspected",
            "rtc_applied": True, "crs": record["grid"]["crs"],
            "native_pixel_spacing_m": record["grid"]["resolution"],
            "source_dimensions_differ": True,
            "incidence_angle_distribution": {
                label: record["observations"][label]["source_member_metadata"]["incidence_angle_statistics_deg"]
                for label in SCENES
            },
            "common_valid_incidence_angle_distribution": common_lia_stats,
        }
        record["downloaded_member_range_bytes"] = member_transfer_bytes
        record["selected_member_compressed_payload_bytes"] = member_payload_bytes
        record["total_selected_member_bytes"] = int(sum(member_transfer_bytes.values()))
        record["total_http_range_bytes_including_indexes_and_metadata"] = int(client.range_bytes_downloaded)
        record["execution_seconds"] = round(time.monotonic() - started, 3)
        record["output_bytes"] = {p.name: p.stat().st_size for p in output_dir.glob("*.tif")}
        record["output_paths"] = [str(p) for p in sorted(output_dir.glob("*.tif"))]
        record["output_paths"].append(str(output_dir / "metadata.json"))
        record["acquisition"]["http_206_count"] = len(record["acquisition"]["download_http_statuses"])
        (output_dir / "metadata.json").write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
        return record
    finally:
        client.close()


if __name__ == "__main__":
    result = acquire()
    print(json.dumps({
        "observations": {k: {
            "scene_id": v["scene_id"], "datetime": v["datetime"],
            "source_dimensions": {pol: {
                "width": result["source_rasters"][k + "-" + pol]["source"]["width"],
                "height": result["source_rasters"][k + "-" + pol]["source"]["height"],
            } for pol in ("hh", "hv")},
            "statistics": v["aligned_statistics"],
        } for k, v in result["observations"].items()},
        "grid": result["grid"], "common_valid_coverage": result["common_valid_coverage"],
        "compatibility": result["compatibility"], "calibration_method": result["calibration_method"],
        "total_selected_member_bytes": result["total_selected_member_bytes"],
        "total_http_range_bytes_including_indexes_and_metadata": result["total_http_range_bytes_including_indexes_and_metadata"],
        "execution_seconds": result["execution_seconds"], "output_paths": result["output_paths"],
    }, indent=2))
