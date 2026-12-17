"""Public Earth Search STAC discovery and bounded COG window acquisition."""
from __future__ import annotations

import json
import math
from app.core import provider
import urllib.error
import urllib.request
import time
from datetime import date
from typing import Any

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.transform import Affine
from rasterio.warp import reproject, transform_bounds, transform_geom
from rasterio.windows import Window, from_bounds

from app.core.errors import ProcessorError

EARTH_SEARCH = "https://earth-search.aws.element84.com/v1"


def search_catalogue(bbox: list[float], start_date: str, end_date: str,
                     max_cloud_cover: float = 20, limit: int = 20,
                     endpoint: str = EARTH_SEARCH) -> list[dict[str, Any]]:
    if len(bbox) != 4 or not all(math.isfinite(float(v)) for v in bbox):
        raise ValueError("bbox must contain four finite coordinates")
    west, south, east, north = map(float, bbox)
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("bbox bounds are invalid WGS84 coordinates")
    start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    if end < start or not 0 <= max_cloud_cover <= 100 or not 1 <= limit <= 100:
        raise ValueError("date range, cloud cover, or result limit is invalid")
    payload = {"collections": ["sentinel-2-l2a"], "bbox": bbox,
               "datetime": f"{start.isoformat()}T00:00:00Z/{end.isoformat()}T23:59:59Z", "limit": limit}
    request = urllib.request.Request(endpoint.rstrip("/") + "/search", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json", "Accept": "application/geo+json"}, method="POST")
    for attempt in range(3):
        try:
            with provider.fetch(request, provider.EARTH, timeout=30) as response:
                data = provider.catalogue(response)
            break
        except urllib.error.HTTPError as exc:
            if attempt < 2 and (exc.code == 429 or exc.code >= 500):
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                try: delay = min(30, max(1, int(retry_after))) if retry_after else 2 ** attempt
                except ValueError: delay = 2 ** attempt
                time.sleep(delay)
                continue
            raise ProcessorError("CATALOGUE_HTTP_ERROR", f"Catalogue returned HTTP {exc.code}", exc.code >= 500 or exc.code == 429) from None
        except (urllib.error.URLError, TimeoutError):
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise ProcessorError("CATALOGUE_UNAVAILABLE", "Satellite catalogue is unavailable", True) from None
        except json.JSONDecodeError:
            raise ProcessorError("CATALOGUE_RESPONSE_INVALID", "Satellite catalogue returned invalid metadata", True) from None
    features = data.get("features", [])
    candidates = []
    for feature in features:
        properties = feature.get("properties") or {}
        cloud = properties.get("eo:cloud_cover")
        if cloud is None or float(cloud) > max_cloud_cover:
            continue
        assets = feature.get("assets") or {}
        aliases = {"green": ("green", "B03", "B3"), "nir": ("nir", "B08", "B8"), "scl": ("scl", "SCL")}
        selected = {}
        for name, keys in aliases.items():
            key = next((candidate for candidate in keys if candidate in assets), None)
            if key:
                selected[name] = assets[key]
        if not all(name in selected for name in aliases):
            continue
        feature["_water_assets"] = selected
        candidates.append(feature)
    candidates.sort(key=lambda item: (item.get("properties", {}).get("datetime", ""),
                                      float(item.get("properties", {}).get("eo:cloud_cover", 100))))
    return candidates


def _bounded_window(dataset: rasterio.io.DatasetReader, bbox: list[float]) -> Window:
    bounds = transform_bounds("EPSG:4326", dataset.crs, *bbox, densify_pts=21)
    raw = from_bounds(*bounds, transform=dataset.transform)
    col, row = math.floor(raw.col_off), math.floor(raw.row_off)
    end_col, end_row = math.ceil(raw.col_off + raw.width), math.ceil(raw.row_off + raw.height)
    raw = Window(col, row, end_col - col, end_row - row)
    window = raw.intersection(Window(0, 0, dataset.width, dataset.height))
    if window.width <= 0 or window.height <= 0:
        raise ValueError("AOI does not overlap a selected Sentinel-2 asset")
    if window.width * window.height > 4_000_000:
        raise ValueError("Water source window exceeds the bounded acquisition limit")
    return window


def acquire_scene(feature: dict[str, Any], bbox: list[float], geometry: dict[str, Any]) -> dict[str, Any]:
    assets = feature.get("_water_assets") or {}
    if not assets:
        raise ValueError("STAC item has no resolved Green, NIR, and SCL assets")
    green_asset = assets["green"]
    if not green_asset.get("href"):
        raise ValueError("Green asset reference is missing")
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF",
                      GDAL_HTTP_MAX_RETRY="2", GDAL_HTTP_RETRY_DELAY="1"):
        with provider.remote_raster(green_asset["href"]) as green_ds:
            window = _bounded_window(green_ds, bbox)
            green = green_ds.read(1, window=window, masked=False)
            green_valid = green_ds.read_masks(1, window=window)
            profile = green_ds.profile.copy()
            profile.update(width=int(window.width), height=int(window.height), transform=green_ds.window_transform(window))
            output_shape = (profile["height"], profile["width"])
            ref_transform, ref_crs = profile["transform"], profile["crs"]
        def align(name: str, resampling: Resampling) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
            asset = assets[name]
            with provider.remote_raster(asset["href"]) as source:
                src_window = _bounded_window(source, bbox)
                values = source.read(1, window=src_window)
                mask = source.read_masks(1, window=src_window)
                src_transform = source.window_transform(src_window)
                destination = np.zeros(output_shape, dtype=values.dtype if name == "scl" else np.float32)
                reproject(values, destination, src_transform=src_transform, src_crs=source.crs, src_nodata=source.nodata,
                          dst_transform=ref_transform, dst_crs=ref_crs, dst_nodata=0, resampling=resampling)
                valid = np.zeros(output_shape, dtype=np.uint8)
                reproject(mask, valid, src_transform=src_transform, src_crs=source.crs, src_nodata=0,
                          dst_transform=ref_transform, dst_crs=ref_crs, dst_nodata=0, resampling=Resampling.nearest)
                band = (asset.get("raster:bands") or [{}])[0]
                return destination, valid, band
        nir, nir_valid, nir_band = align("nir", Resampling.bilinear)
        scl, scl_valid, _ = align("scl", Resampling.nearest)
    aoi_geom = transform_geom("EPSG:4326", ref_crs, geometry)
    inside = geometry_mask([aoi_geom], out_shape=output_shape, transform=ref_transform, invert=True, all_touched=False)
    green_valid = (green_valid > 0).astype(np.uint8) * inside.astype(np.uint8)
    nir_valid = (nir_valid > 0).astype(np.uint8) * inside.astype(np.uint8)
    scl_valid = (scl_valid > 0).astype(np.uint8) * inside.astype(np.uint8)
    green_band = (green_asset.get("raster:bands") or [{}])[0]
    props = feature.get("properties") or {}
    for name, band in (("green", green_band), ("nir", nir_band)):
        if "scale" not in band or "offset" not in band:
            raise ValueError(f"Missing {name} reflectance calibration metadata")
        if not math.isfinite(float(band["scale"])) or float(band["scale"]) <= 0 or not math.isfinite(float(band["offset"])):
            raise ValueError(f"Invalid {name} reflectance calibration metadata")
    return {"green": green, "nir": nir, "scl": scl.astype(np.uint8), "green_mask": green_valid,
            "nir_mask": nir_valid, "scl_mask": scl_valid, "profile": profile,
            "green_scale": float(green_band.get("scale", 1.0)), "green_offset": float(green_band.get("offset", 0.0)),
            "nir_scale": float(nir_band.get("scale", 1.0)), "nir_offset": float(nir_band.get("offset", 0.0)),
            "scene": {"scene_id": feature.get("id"), "datetime": props.get("datetime"),
                      "cloud_cover_percent": props.get("eo:cloud_cover"), "provider": "Earth Search",
                      "license": props.get("license") or "Copernicus Sentinel data terms",
                      "collection": "sentinel-2-l2a", "bbox_wgs84": bbox}}
