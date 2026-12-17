"""Bounded STAC acquisition for Landsat L2SP and Sentinel-2 AOI windows.

Temporary provider signatures are held in memory and deliberately omitted from
metadata. This adapter writes only requested raster windows.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any
from app.core import provider as external
from urllib.parse import urlsplit, urlunsplit

import numpy as np
import rasterio
from rasterio.windows import Window, from_bounds, transform as window_transform
from rasterio.warp import transform_bounds

EARTH_SEARCH = "https://earth-search.aws.element84.com/v1"
PLANETARY_COMPUTER = "https://planetarycomputer.microsoft.com/api/stac/v1"
PC_SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"
COLLECTION = "landsat-c2-l2"
LANDSAT_KEYS = ("lwir11", "qa_pixel", "qa")
SENTINEL_KEYS = ("red", "nir", "scl")


def _json_request(url: str, payload: dict[str, Any] | None = None, timeout: int = 30) -> dict[str, Any]:
    body = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(url, data=body, headers={
        "Accept": "application/geo+json, application/json",
        **({"Content-Type": "application/json"} if body is not None else {}),
    })
    with external.fetch(request, external.PC if url.startswith(PLANETARY_COMPUTER + "/") else external.EARTH, timeout=timeout) as response:
        return external.catalogue(response)


def search(endpoint: str, collection: str, bbox: list[float], start_date: str,
           end_date: str, cloud_limit: float, limit: int = 100) -> list[dict[str, Any]]:
    """Search one STAC endpoint, then apply stable local metadata filters."""
    doc = _json_request(endpoint.rstrip("/") + "/search", {
        "collections": [collection], "bbox": bbox,
        "datetime": f"{start_date}T00:00:00Z/{end_date}T23:59:59Z", "limit": limit,
        "query": {"eo:cloud_cover": {"lte": cloud_limit}},
    })
    items = doc.get("features", [])
    return [item for item in items
            if float(item.get("properties", {}).get("eo:cloud_cover", 100)) <= cloud_limit]


def choose_landsat(items: list[dict[str, Any]], target_date: str) -> dict[str, Any]:
    target = date.fromisoformat(target_date[:10])
    candidates = [item for item in items
                  if item.get("properties", {}).get("landsat:correction") == "L2SP"
                  and item.get("id", "").startswith(("LC08_L2SP_", "LC09_L2SP_"))
                  and all(k in item.get("assets", {}) for k in LANDSAT_KEYS)]
    if not candidates:
        raise ValueError("No Landsat 8/9 L2SP item with ST_B10, QA_PIXEL and ST_QA assets")
    return min(candidates, key=lambda item: (
        abs((date.fromisoformat(item["properties"]["datetime"][:10]) - target).days),
        float(item["properties"].get("eo:cloud_cover", 100))))


def choose_sentinel(items: list[dict[str, Any]], target_date: str) -> dict[str, Any]:
    target = date.fromisoformat(target_date[:10])
    candidates = [item for item in items if all(k in item.get("assets", {}) for k in SENTINEL_KEYS)]
    if not candidates:
        raise ValueError("No Sentinel-2 item with red, nir and scl assets")
    return min(candidates, key=lambda item: abs(
        (date.fromisoformat(item["properties"]["datetime"][:10]) - target).days))


def _sign_landsat(item: dict[str, Any]) -> tuple[dict[str, str], int]:
    request = urllib.request.Request(PC_SIGN, headers={"Accept": "application/json"})
    with external.fetch(request, external.PC, timeout=30) as response:
        status = int(response.status)
        doc = external.catalogue(response)
    token = doc.get("token")
    if not token:
        raise RuntimeError("Planetary Computer signing response did not contain a token")
    signed: dict[str, str] = {}
    for key in LANDSAT_KEYS:
        parts = external.destination(item["assets"][key]["href"], external.LANDSAT[:1])
        query = "&".join(p for p in (parts.query, token.lstrip("?")) if p)
        signed[key] = urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))
    return signed, status


def _asset_hrefs(item: dict[str, Any], *, planetary: bool) -> tuple[dict[str, str], int | None]:
    hrefs = {key: item["assets"][key]["href"] for key in LANDSAT_KEYS}
    requester_pays = any(item["assets"][key].get("storage:requester_pays") is True
                         for key in LANDSAT_KEYS)
    if planetary:
        return _sign_landsat(item)
    if requester_pays and not (os.getenv("AWS_ACCESS_KEY_ID") and os.getenv("AWS_SECRET_ACCESS_KEY")):
        raise PermissionError("Earth Search assets require requester-pays signing; use the bounded Planetary Computer fallback")
    return hrefs, None


def _window(ds: rasterio.io.DatasetReader, bbox: list[float]) -> Window:
    bounds = transform_bounds("EPSG:4326", ds.crs, *bbox, densify_pts=21)
    raw = from_bounds(*bounds, transform=ds.transform)
    c0, r0 = max(0, int(np.floor(raw.col_off))), max(0, int(np.floor(raw.row_off)))
    c1, r1 = min(ds.width, int(np.ceil(raw.col_off + raw.width))), min(ds.height, int(np.ceil(raw.row_off + raw.height)))
    if c1 <= c0 or r1 <= r0:
        raise ValueError("Requested AOI does not intersect STAC asset")
    return Window(c0, r0, c1-c0, r1-r0)


def _read_asset(href: str, bbox: list[float], destination: Path, hosts=external.SENTINEL) -> dict[str, Any]:
    try:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                          CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff"):
            with external.remote_raster(href, hosts) as src:
                window = _window(src, bbox)
                transform = window_transform(window, src.transform)
                profile = src.profile.copy()
                profile.update(width=int(window.width), height=int(window.height), transform=transform,
                               tiled=False, compress="deflate")
                with rasterio.open(destination, "w", **profile) as dst:
                    dst.write(src.read(1, window=window), 1)
                    dst.write_mask(src.read_masks(1, window=window))
                return {"width": int(window.width), "height": int(window.height),
                        "crs": str(src.crs), "transform": list(transform), "dtype": src.dtypes[0],
                        "nodata": src.nodata, "resolution_m": list(src.res),
                        "scale": src.scales[0], "offset": src.offsets[0],
                        "bytes": destination.stat().st_size}
    except Exception:
        destination.unlink(missing_ok=True)
        # Rasterio exceptions can include provider signed URLs; return a safe error only.
        raise RuntimeError("Remote raster window read failed; provider URL and response details were redacted") from None


def _calibrate(source: Path, destination: Path, scale: float, offset: float, units: str) -> None:
    """Apply the STAC product scale exactly once and retain invalid pixels."""
    with rasterio.open(source) as src:
        raw = src.read(1)
        valid = (src.read_masks(1) > 0) & np.isfinite(raw)
        if src.nodata is not None:
            valid &= raw != src.nodata
        out = np.full(raw.shape, -9999.0, dtype=np.float32)
        out[valid] = raw[valid].astype(np.float32) * np.float32(scale) + np.float32(offset)
        profile = src.profile.copy(); profile.update(dtype="float32", nodata=-9999.0, compress="deflate")
        with rasterio.open(destination, "w", **profile) as dst:
            dst.write(out, 1); dst.write_mask(valid.astype("uint8") * 255)
            dst.update_tags(units=units, scale=str(scale), offset=str(offset), scale_applied="once")


def acquire(output_dir: str | Path, bbox: list[float], start_date: str, end_date: str,
            cloud_limit: float = 20, vegetation_scene_id: str | None = None) -> dict[str, Any]:
    """Search primary + one public signed fallback and crop three inputs per sensor."""
    started = time.monotonic()
    out = Path(output_dir); thermal = out / "rasters"; optical = out / "vegetation"
    thermal.mkdir(parents=True, exist_ok=True); optical.mkdir(parents=True, exist_ok=True)
    primary_items = search(EARTH_SEARCH, COLLECTION, bbox, start_date, end_date, cloud_limit)
    landsat = choose_landsat(primary_items, start_date)
    fallback = any(landsat["assets"][key].get("storage:requester_pays") is True for key in LANDSAT_KEYS) and not (
        os.getenv("AWS_ACCESS_KEY_ID") and os.getenv("AWS_SECRET_ACCESS_KEY"))
    provider = "Earth Search"
    if fallback:
        candidates = search(PLANETARY_COMPUTER, COLLECTION, bbox, start_date, end_date, cloud_limit)
        landsat = next((x for x in candidates if x["id"] == landsat["id"]), None)
        if landsat is None:
            raise RuntimeError("Selected Landsat scene is absent from the bounded Planetary Computer search")
        hrefs, signing_status = _asset_hrefs(landsat, planetary=True)
        provider = "Microsoft Planetary Computer (bounded fallback)"
    else:
        hrefs, signing_status = _asset_hrefs(landsat, planetary=False)
    thermal_info: dict[str, Any] = {}
    for key, filename in zip(LANDSAT_KEYS, ("surface-temperature-dn.tif", "qa-pixel.tif", "surface-temperature-uncertainty-dn.tif")):
        thermal_info[key] = _read_asset(hrefs[key], bbox, thermal / filename, external.LANDSAT)
        band = landsat["assets"][key].get("raster:bands", [{}])[0]
        thermal_info[key]["product_scale"] = band.get("scale")
        thermal_info[key]["product_offset"] = band.get("offset")
        if key in ("lwir11", "qa"):
            scale = float(band.get("scale", 1.0 if key == "lwir11" else 0.01))
            offset = float(band.get("offset", 0.0 if key == "qa" else 149.0))
            calibrated_name = "surface-temperature-k.tif" if key == "lwir11" else "surface-temperature-uncertainty-k.tif"
            _calibrate(thermal / filename, thermal / calibrated_name, scale, offset,
                       "K" if key == "lwir11" else "K uncertainty")

    sentinel_items = search(EARTH_SEARCH, "sentinel-2-l2a", bbox, start_date, end_date, cloud_limit)
    sentinel = (next((x for x in sentinel_items if x["id"] == vegetation_scene_id), None)
                if vegetation_scene_id else None)
    if sentinel is None:
        sentinel = choose_sentinel(sentinel_items, landsat["properties"]["datetime"])
    optical_info = {}
    for key in SENTINEL_KEYS:
        asset = sentinel["assets"][key]
        optical_info[key] = _read_asset(asset["href"], bbox, optical / f"{key}.tif")
        if key in ("red", "nir"):
            band = (asset.get("raster:bands") or [{}])[0]
            if "scale" not in band or "offset" not in band:
                raise ValueError("Sentinel reflectance calibration metadata is missing")
            optical_info[key]["scale"] = float(band["scale"])
            optical_info[key]["offset"] = float(band["offset"])
    doc = {
        "provider": provider, "collection": COLLECTION, "scene_id": landsat["id"],
        "observation_datetime": landsat["properties"]["datetime"],
        "cloud_cover_percent": landsat["properties"].get("eo:cloud_cover"),
        "assets": thermal_info, "signing_http_status": signing_status,
        "sentinel2": {"scene_id": sentinel["id"], "observation_datetime": sentinel["properties"]["datetime"],
                      "assets": optical_info},
        "aoi_bbox_epsg4326": bbox, "source_href_persisted": False,
        "execution_seconds": round(time.monotonic() - started, 3),
    }
    # Strip potentially sensitive details by persisting only IDs and measured raster metadata.
    (out / "acquisition.json").write_text(json.dumps(doc, indent=2, allow_nan=False) + "\n")
    return doc
