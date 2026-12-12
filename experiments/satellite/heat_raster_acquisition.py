#!/usr/bin/env python3
"""Acquire Landsat Collection 2 surface-temperature AOI windows."""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import numpy as np
import rasterio
import requests
from pystac_client import Client
from rasterio.enums import Resampling
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import Window, from_bounds, transform as window_transform

from raster_acquisition import projected_bounds


AOI = [72.895, 19.115, 72.925, 19.140]
START = "2025-03-01T00:00:00Z"
END = "2025-05-31T23:59:59Z"
MAX_CLOUD = 20.0
COLLECTION = "landsat-c2-l2"
EARTH_SEARCH = "https://earth-search.aws.element84.com/v1"
PLANETARY_COMPUTER = "https://planetarycomputer.microsoft.com/api/stac/v1"
PC_SIGNING_ENDPOINT = "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"
OUTPUT = Path("experiments/satellite/output/heat/rasters")
SENTINEL_RESULTS = Path("experiments/satellite/output/catalogue-results.json")
SELECTED_SENTINEL_SCENE = "S2C_43QBB_20250312_0_L2A"
ST_SCALE = 0.00341802
ST_OFFSET = 149.0
ST_QA_SCALE = 0.01
ST_QA_OFFSET = 0.0
ST_NODATA = 0
ST_QA_NODATA = -9999
QA_EXCLUDE_BITS = sum(1 << bit for bit in range(6))  # fill, dilated cloud, cirrus, cloud, shadow, snow


class CurlRangeCounter:
    """Count GDAL/libcurl Content-Range bytes without retaining or printing URLs."""

    _RANGE = re.compile(rb"content-range:\s*bytes\s+(\d+)-(\d+)/(?:\d+|\*)", re.I)

    def __init__(self):
        self.bytes = 0
        self._reader = None
        self._thread = None

    def __enter__(self):
        sys.stderr.flush()
        self._stderr = os.dup(2)
        self._read_fd, write_fd = os.pipe()
        os.dup2(write_fd, 2)
        os.close(write_fd)
        self._thread = threading.Thread(target=self._consume, daemon=True)
        self._thread.start()
        return self

    def _consume(self):
        pending = b""
        while True:
            chunk = os.read(self._read_fd, 4096)
            if not chunk:
                break
            pending += chunk
            lines = pending.split(b"\n")
            pending = lines.pop()
            for line in lines:
                match = self._RANGE.search(line)
                if match:
                    self.bytes += int(match.group(2)) - int(match.group(1)) + 1
        if pending:
            match = self._RANGE.search(pending)
            if match:
                self.bytes += int(match.group(2)) - int(match.group(1)) + 1
        os.close(self._read_fd)

    def __exit__(self, exc_type, exc_value, traceback):
        sys.stderr.flush()
        os.dup2(self._stderr, 2)
        os.close(self._stderr)
        self._thread.join(timeout=10)


def _is_l2sp(item) -> bool:
    return (item.properties.get("landsat:correction") == "L2SP"
            and item.id.startswith(("LC08_L2SP_", "LC09_L2SP_")))


def _query(endpoint: str):
    client = Client.open(endpoint, timeout=30)
    search = client.search(
        collections=[COLLECTION], bbox=AOI, datetime="{}/{}".format(START, END),
        limit=100, query={"eo:cloud_cover": {"lte": MAX_CLOUD}},
    )
    return [item for item in search.items()
            if _is_l2sp(item) and item.properties.get("eo:cloud_cover", 100) <= MAX_CLOUD
            and all(key in item.assets for key in ("lwir11", "qa_pixel", "qa"))]


def _select_scene(items, sentinel_datetime: str):
    if not items:
        raise RuntimeError("No Landsat L2SP scenes with ST_B10, QA_PIXEL, and ST uncertainty assets found")
    target = date.fromisoformat(sentinel_datetime[:10])
    # Prefer a close-in-time scene for the subsequent optical NDVI pairing, then lower cloud cover.
    return min(items, key=lambda item: (
        abs((date.fromisoformat(item.properties["datetime"][:10]) - target).days),
        item.properties.get("eo:cloud_cover", 100),
    ))


def _signed_item_assets(item):
    """Sign the fallback collection in memory; never persist or log SAS URLs/tokens."""
    response = requests.get(PC_SIGNING_ENDPOINT, timeout=30)
    status = response.status_code
    response.raise_for_status()
    token = response.json().get("token")
    if not token:
        raise RuntimeError("Planetary Computer returned no read token")
    signed = {}
    for key in ("lwir11", "qa_pixel", "qa"):
        href = item.assets[key].href
        parts = urlsplit(href)
        query = parts.query
        if token:
            query = "&".join(part for part in (query, token.lstrip("?")) if part)
        signed[key] = urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))
    return signed, status


def _window(ds) -> Window:
    bounds = transform_bounds("EPSG:4326", ds.crs, *AOI, densify_pts=21)
    raw = from_bounds(*bounds, transform=ds.transform)
    col0, row0 = max(0, int(np.floor(raw.col_off))), max(0, int(np.floor(raw.row_off)))
    col1 = min(ds.width, int(np.ceil(raw.col_off + raw.width)))
    row1 = min(ds.height, int(np.ceil(raw.row_off + raw.height)))
    if col1 <= col0 or row1 <= row0:
        raise ValueError("AOI does not intersect the source raster")
    return Window(col0, row0, col1 - col0, row1 - row0)


def _read_window(href: str, asset_key: str):
    try:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                          CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
                          CPL_CURL_VERBOSE="YES"):
            with rasterio.open(href) as ds:
                window = _window(ds)
                values = ds.read(1, window=window, masked=False)
                valid = ds.read_masks(1, window=window) > 0
                profile = ds.profile.copy()
                profile.update(width=int(window.width), height=int(window.height),
                               transform=window_transform(window, ds.transform), tiled=False)
                meta = {"crs": ds.crs, "transform": window_transform(window, ds.transform),
                        "resolution": list(ds.res), "dtype": ds.dtypes[0], "nodata": ds.nodata,
                        "scale": ds.scales[0], "offset": ds.offsets[0],
                        "width": int(window.width), "height": int(window.height)}
        return values, valid, profile, meta
    except Exception as exc:
        # Rasterio/GDAL errors can include the short-lived SAS query string.
        safe_error = re.sub(r"https?://\S+", "[asset URL redacted]", str(exc))
        raise RuntimeError("{} AOI window read failed: {}".format(asset_key, safe_error)) from None


def _align_to_reference(values, valid, source_profile, ref_profile, *, resampling, nodata):
    if (values.shape == (ref_profile["height"], ref_profile["width"])
            and source_profile["crs"] == ref_profile["crs"]
            and source_profile["transform"] == ref_profile["transform"]):
        return values, valid
    destination = np.full((ref_profile["height"], ref_profile["width"]), nodata, dtype=values.dtype)
    reproject(source=values, destination=destination, src_transform=source_profile["transform"],
              src_crs=source_profile["crs"], src_nodata=nodata,
              dst_transform=ref_profile["transform"], dst_crs=ref_profile["crs"],
              dst_nodata=nodata, resampling=resampling)
    valid_out = np.zeros(destination.shape, dtype=np.uint8)
    reproject(source=valid.astype(np.uint8), destination=valid_out,
              src_transform=source_profile["transform"], src_crs=source_profile["crs"],
              dst_transform=ref_profile["transform"], dst_crs=ref_profile["crs"],
              resampling=Resampling.nearest)
    return destination, valid_out.astype(bool)


def _write(path: Path, array: np.ndarray, profile: dict, dtype: str, nodata, tags=None):
    output = profile.copy()
    output.update(driver="GTiff", count=1, dtype=dtype, nodata=nodata,
                  compress="deflate", tiled=False)
    with rasterio.open(path, "w", **output) as ds:
        ds.write(array.astype(dtype, copy=False), 1)
        if tags:
            ds.update_tags(**tags)


def _qa_invalid_mask(qa: np.ndarray, qa_read_valid: np.ndarray) -> np.ndarray:
    return (~qa_read_valid) | ((qa.astype(np.uint16) & QA_EXCLUDE_BITS) != 0)


def acquire(output_dir: Path = OUTPUT):
    started = time.monotonic()
    sentinel_doc = json.loads(SENTINEL_RESULTS.read_text())
    sentinel = next((scene for scene in sentinel_doc["scenes"]
                     if scene["scene_id"] == SELECTED_SENTINEL_SCENE), None)
    if sentinel is None:
        raise RuntimeError("selected Sentinel-2 scene is absent from the saved catalogue results")

    primary_items = _query(EARTH_SEARCH)
    primary = _select_scene(primary_items, sentinel["observation_datetime"])
    selected_id = primary.id
    primary_requester_pays = any(
        asset.extra_fields.get("storage:requester_pays") is True
        for asset in (primary.assets["lwir11"], primary.assets["qa_pixel"], primary.assets["qa"])
    )
    aws_configured = bool(os.environ.get("AWS_ACCESS_KEY_ID") and os.environ.get("AWS_SECRET_ACCESS_KEY"))
    # The validated local environment has no AWS signing credentials; requester-pays reads can incur charges.
    # The single allowed fallback is Planetary Computer, whose public SAS tokens are temporary and free to use.
    use_fallback = primary_requester_pays and not aws_configured
    if use_fallback:
        fallback_items = _query(PLANETARY_COMPUTER)
        item = next((candidate for candidate in fallback_items if candidate.id == selected_id), None)
        if item is None:
            raise RuntimeError("selected Earth Search scene is absent from the bounded fallback catalogue query")
        hrefs, signing_status = _signed_item_assets(item)
        provider = "Microsoft Planetary Computer (single fallback after Earth Search requester-pays block)"
    else:
        item = primary
        hrefs = {key: item.assets[key].href for key in ("lwir11", "qa_pixel", "qa")}
        signing_status = None
        provider = "Earth Search (Element 84)"

    st_band_meta = item.assets["lwir11"].extra_fields.get("raster:bands", [{}])[0]
    qa_band_meta = item.assets["qa_pixel"].extra_fields.get("raster:bands", [{}])[0]
    stqa_band_meta = item.assets["qa"].extra_fields.get("raster:bands", [{}])[0]
    scale = float(st_band_meta.get("scale", ST_SCALE))
    offset = float(st_band_meta.get("offset", ST_OFFSET))
    uncertainty_scale = float(stqa_band_meta.get("scale", ST_QA_SCALE))
    uncertainty_offset = float(stqa_band_meta.get("offset", ST_QA_OFFSET))
    if not (np.isclose(scale, ST_SCALE) and np.isclose(offset, ST_OFFSET)):
        raise ValueError("Landsat ST_B10 scale/offset do not match the verified Collection 2 product metadata")
    if not np.isclose(uncertainty_scale, ST_QA_SCALE):
        raise ValueError("Landsat ST_QA scale does not match the STAC asset metadata")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    with CurlRangeCounter() as transfer_counter:
        st_dn, st_mask, st_profile, st_meta = _read_window(hrefs["lwir11"], "lwir11")
        qa, qa_mask, qa_profile, qa_meta = _read_window(hrefs["qa_pixel"], "qa_pixel")
        stqa_dn, stqa_mask, stqa_profile, stqa_meta = _read_window(hrefs["qa"], "qa")

    qa, qa_mask = _align_to_reference(qa, qa_mask, qa_profile, st_profile,
                                      resampling=Resampling.nearest, nodata=1)
    stqa_dn, stqa_mask = _align_to_reference(stqa_dn, stqa_mask, stqa_profile, st_profile,
                                             resampling=Resampling.bilinear, nodata=ST_QA_NODATA)
    st_valid = st_mask & (st_dn != ST_NODATA)
    qa_invalid = _qa_invalid_mask(qa, qa_mask)
    valid = st_valid & ~qa_invalid
    uncertainty_valid = stqa_mask & (stqa_dn != ST_QA_NODATA)
    temp_k = np.full(st_dn.shape, -9999.0, dtype=np.float32)
    temp_k[valid] = st_dn[valid].astype(np.float32) * scale + offset
    uncertainty_k = np.full(st_dn.shape, -9999.0, dtype=np.float32)
    uncertainty_k[uncertainty_valid] = (stqa_dn[uncertainty_valid].astype(np.float32)
                                        * uncertainty_scale + uncertainty_offset)

    if valid.sum() == 0:
        raise RuntimeError("no valid surface-temperature pixels remain after QA masking")
    profile = st_profile.copy()
    _write(output_dir / "surface-temperature-dn.tif", st_dn, profile, "uint16", ST_NODATA,
           {"units": "DN", "scale_factor": str(scale), "add_offset": str(offset), "scale_applied": "false"})
    _write(output_dir / "surface-temperature-k.tif", temp_k, profile, "float32", -9999.0,
           {"units": "K", "scale_applied": "true", "source_scale_factor": str(scale),
            "source_add_offset": str(offset)})
    _write(output_dir / "qa-pixel.tif", qa, profile, "uint16", None,
           {"units": "bit-packed QA_PIXEL", "resampling": "nearest"})
    _write(output_dir / "surface-temperature-uncertainty-dn.tif", stqa_dn, profile, "int16", ST_QA_NODATA,
           {"units": "ST_QA DN", "scale_factor": str(uncertainty_scale),
            "add_offset": str(uncertainty_offset), "scale_applied": "false"})
    _write(output_dir / "surface-temperature-uncertainty-k.tif", uncertainty_k, profile, "float32", -9999.0,
           {"units": "K uncertainty", "scale_applied": "true",
            "source_scale_factor": str(uncertainty_scale)})

    dn_samples = st_dn[valid].astype(np.float64)
    k_samples = temp_k[valid].astype(np.float64)
    unc_samples = uncertainty_k[uncertainty_valid].astype(np.float64)
    valid_count = int(valid.sum())
    inside_count = int(st_dn.size)
    seconds = round(time.monotonic() - started, 3)
    files = sorted(output_dir.glob("*.tif"))
    metadata = {
        "status": "acquired",
        "provider": provider,
        "collection": COLLECTION,
        "scene_id": item.id,
        "scene_id_earth_search": primary.id,
        "landsat_product_id": item.properties.get("landsat:scene_id"),
        "platform": item.properties.get("platform"),
        "processing_level": item.properties.get("landsat:correction"),
        "collection_category": item.properties.get("landsat:collection_category"),
        "observation_datetime": item.properties.get("datetime"),
        "cloud_cover_percent_scene": item.properties.get("eo:cloud_cover"),
        "cloud_cover_percent_land": item.properties.get("landsat:cloud_cover_land"),
        "aoi_bbox_epsg4326": AOI,
        "sentinel2_reference": {
            "scene_id": sentinel["scene_id"], "datetime": sentinel["observation_datetime"],
            "cloud_cover_percent": sentinel["cloud_cover_percent"],
            "date_difference_days": abs((date.fromisoformat(item.properties["datetime"][:10])
                                          - date.fromisoformat(sentinel["observation_datetime"][:10])).days),
        },
        "assets": {
            "lwir11": {"key": "lwir11", "product_band": "ST_B10 / TIRS Band 10",
                       "dtype": st_meta["dtype"], "source_nodata": st_meta["nodata"],
                       "rasterio_scales_offsets": [st_meta["scale"], st_meta["offset"]],
                       "stac_raster_band_metadata": st_band_meta,
                       "scale": scale, "offset": offset, "units": "Kelvin",
                       "source_resolution_m": st_meta["resolution"]},
            "qa_pixel": {"key": "qa_pixel", "dtype": qa_meta["dtype"],
                         "source_nodata": qa_meta["nodata"],
                         "stac_raster_band_metadata": qa_band_meta, "bitfield_semantics": {
                             "0": "fill", "1": "dilated cloud", "2": "cirrus",
                             "3": "cloud", "4": "cloud shadow", "5": "snow/ice",
                             "6": "clear flag", "7": "water flag"},
                         "invalidated_bits": [0, 1, 2, 3, 4, 5]},
            "qa": {"key": "qa", "provider_equivalent": "ST_QA",
                   "dtype": stqa_meta["dtype"], "source_nodata": stqa_meta["nodata"],
                   "rasterio_scales_offsets": [stqa_meta["scale"], stqa_meta["offset"]],
                   "stac_raster_band_metadata": stqa_band_meta,
                   "scale": uncertainty_scale, "offset": uncertainty_offset,
                   "units": "Kelvin uncertainty"},
        },
        "conversion": {
            "temperature_kelvin": "DN * {} + {}".format(scale, offset),
            "scale_applied_once": True,
            "uncertainty_kelvin": "ST_QA_DN * {} + {}".format(uncertainty_scale, uncertainty_offset),
            "official_documentation": {
                "temperature_scale": "https://www.usgs.gov/faqs/how-do-i-use-a-scale-factor-landsat-level-2-science-products",
                "qa_pixel_and_st_qa": "https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands",
                "product_guide": "https://www.usgs.gov/media/files/landsat-8-9-collection-2-level-2-science-product-guide/",
            },
        },
        "grid": {"width": int(st_dn.shape[1]), "height": int(st_dn.shape[0]),
                 "crs": str(st_meta["crs"]), "transform": list(st_meta["transform"]),
                 "pixel_size_m": st_meta["resolution"]},
        "alignment": {"all_outputs_share_st_b10_grid": True,
                      "categorical_qa_resampling": "nearest if required",
                      "uncertainty_resampling": "bilinear if required; invalid source cells preserved"},
        "quality": {"aoi_window_pixels": inside_count, "valid_temperature_pixels": valid_count,
                    "invalid_temperature_pixels": inside_count - valid_count,
                    "valid_coverage_percent": 100.0 * valid_count / inside_count,
                    "qa_exclusion_pixel_counts": {
                        "fill": int(np.count_nonzero((qa & (1 << 0)) != 0)),
                        "dilated_cloud": int(np.count_nonzero((qa & (1 << 1)) != 0)),
                        "cirrus": int(np.count_nonzero((qa & (1 << 2)) != 0)),
                        "cloud": int(np.count_nonzero((qa & (1 << 3)) != 0)),
                        "cloud_shadow": int(np.count_nonzero((qa & (1 << 4)) != 0)),
                        "snow_ice": int(np.count_nonzero((qa & (1 << 5)) != 0)),
                    }},
        "statistics": {
            "surface_temperature_dn": {"minimum": int(dn_samples.min()), "maximum": int(dn_samples.max()),
                                        "mean": float(dn_samples.mean()), "median": float(np.median(dn_samples)),
                                        "valid_pixels": valid_count},
            "surface_temperature_kelvin": {"minimum": float(k_samples.min()), "maximum": float(k_samples.max()),
                                             "mean": float(k_samples.mean()), "median": float(np.median(k_samples)),
                                             "valid_pixels": valid_count},
            "uncertainty_kelvin": {"minimum": float(unc_samples.min()), "maximum": float(unc_samples.max()),
                                   "mean": float(unc_samples.mean()), "median": float(np.median(unc_samples)),
                                   "valid_pixels": int(unc_samples.size)},
        },
        "access": {"earth_search_collection_license": "proprietary (collection field)",
                   "earth_search_requester_pays": primary_requester_pays,
                   "aws_signing_credentials_available": aws_configured,
                   "fallback_signing_http_status": signing_status,
                   "signed_urls_or_tokens_persisted": False,
                   "gdal_range_response_bytes": transfer_counter.bytes,
                   "transfer_byte_measurement": "sum of GDAL/libcurl Content-Range response lengths"},
        "output_bytes": {path.name: path.stat().st_size for path in files},
        "total_output_bytes": sum(path.stat().st_size for path in files),
        "execution_seconds": seconds,
        "limitations": [
            "Earth Search S3 assets are requester-pays and were not fetched because AWS signing credentials were unavailable; one Microsoft Planetary Computer fallback was used.",
            "ST_B10 provides surface temperature (not air temperature); QA masks remain necessary for clouds and other invalid conditions.",
            "No hotspot classification or heat-risk inference was performed.",
        ],
    }
    (output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2, allow_nan=False) + "\n")
    return metadata


if __name__ == "__main__":
    result = acquire()
    safe = {key: result[key] for key in (
        "provider", "scene_id", "observation_datetime", "grid", "quality", "statistics",
        "access", "output_bytes", "total_output_bytes", "execution_seconds")}
    print(json.dumps(safe, indent=2, allow_nan=False))
