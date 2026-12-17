"""Bounded Sentinel-2 L2A STAC and COG window adapter."""
from __future__ import annotations

import json
import math
import os
from datetime import date
from pathlib import Path
from app.core import provider
from urllib.request import Request
from urllib.parse import urlparse

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.warp import reproject, transform_bounds, transform_geom
from rasterio.windows import Window, from_bounds

from app.geospatial.primitives import validate_aoi

STAC = "https://earth-search.aws.element84.com/v1"
BANDS = {"red": "B04", "nir": "B08", "swir16": "B11", "scl": None}


def search(bbox, day, max_cloud=20):
    day = date.fromisoformat(day).isoformat()
    payload = {"collections": ["sentinel-2-l2a"], "bbox": bbox,
               "datetime": f"{day}T00:00:00Z/{day}T23:59:59Z", "limit": 30}
    request = Request(STAC + "/search", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"}, method="POST")
    with provider.fetch(request, provider.EARTH, timeout=30) as response:
        features = provider.catalogue(response).get("features", [])
    return [f for f in features if f.get("properties", {}).get("eo:cloud_cover", 101) <= max_cloud
            and all(k in f.get("assets", {}) for k in BANDS)]


def select_pair(first, second):
    # Tile and platform reduce differences. Relative orbit is checked when provided.
    def signature(f):
        p = f.get("properties", {})
        parts = f.get("id", "").split("_")
        return (p.get("platform"), parts[1] if len(parts) > 2 else None,
                p.get("s2:processing_baseline"), p.get("sat:relative_orbit"), p.get("sat:orbit_state"))
    pairs = [(a, b) for a in first for b in second
             if signature(a)[:3] == signature(b)[:3] and all(signature(a)[:3])
             and all(x == y for x, y in zip(signature(a)[3:], signature(b)[3:]))
             and a["id"] != b["id"]]
    if not pairs:
        raise ValueError("No comparable same-platform, tile and processing-baseline observations")
    return min(pairs, key=lambda pair: sum(float(f["properties"]["eo:cloud_cover"]) for f in pair))


def _window(ds, bbox, require_full=True):
    if ds.crs is None:
        raise ValueError("Source CRS is missing")
    bounds = transform_bounds("EPSG:4326", ds.crs, *bbox, densify_pts=21)
    raw = from_bounds(*bounds, transform=ds.transform)
    x, y = math.floor(raw.col_off), math.floor(raw.row_off)
    end_x, end_y = math.ceil(raw.col_off + raw.width), math.ceil(raw.row_off + raw.height)
    win = Window(x, y, end_x - x, end_y - y)
    if require_full and (x < 0 or y < 0 or end_x > ds.width or end_y > ds.height):
        raise ValueError("Source raster does not cover the complete requested AOI")
    win = win.intersection(Window(0, 0, ds.width, ds.height))
    if win.width <= 0 or win.height <= 0:
        raise ValueError("Source raster does not overlap the requested AOI")
    if win.width * win.height > 4_000_000:
        raise ValueError("Source window exceeds the bounded acquisition limit")
    return win


def acquire(feature, bbox, geometry, cache_dir=None):
    """Read only the AOI window, using SWIR's native grid. Cache entries retain raw DN."""
    validate_aoi(geometry)
    assets = feature["assets"]
    scene_id = feature["id"]
    cache = Path(cache_dir) if cache_dir else None
    if cache:
        meta = json.loads((cache / "metadata.json").read_text())
        if meta.get("scene_id") != scene_id or list(meta.get("bbox_wgs84", [])) != list(bbox):
            raise ValueError("Cache scene or bounds do not match")
    arrays, masks, calibration = {}, {}, {}
    profile = None
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="2",
                      GDAL_HTTP_RETRY_DELAY="1"):
        for name in ("swir16", "red", "nir", "scl"):
            asset = assets[name]
            if BANDS[name] and not any(b.get("name") == BANDS[name] for b in asset.get("eo:bands", [])):
                raise ValueError("Unexpected Sentinel band identity")
            bands = asset.get("raster:bands") or []
            if name != "scl":
                if not bands or "scale" not in bands[0] or "offset" not in bands[0]:
                    raise ValueError("Missing reflectance calibration metadata")
                scale, offset = float(bands[0]["scale"]), float(bands[0]["offset"])
                if not math.isfinite(scale) or scale <= 0 or not math.isfinite(offset):
                    raise ValueError("Invalid reflectance calibration")
                calibration[name] = {"scale": scale, "offset": offset}
            href = asset["href"]
            parsed = urlparse(href)
            if parsed.scheme != "https" or parsed.hostname not in {
                "sentinel-cogs.s3.us-west-2.amazonaws.com", "sentinel-cogs.s3.amazonaws.com"
            } or parsed.username or parsed.password:
                raise ValueError("Unexpected Sentinel COG source")
            source = str(cache / (name + ".tif")) if cache and (cache / (name + ".tif")).is_file() else href
            with (rasterio.open(source) if source != href else provider.remote_raster(href)) as ds:
                # The reference grid must cover the entire AOI. Other bands may
                # have partial cached windows; reprojected masks mark missing edges invalid.
                win = _window(ds, bbox, require_full=profile is None)
                data = ds.read(1, window=win)
                valid = ds.read_masks(1, window=win) > 0
                transform = ds.window_transform(win)
                if profile is None:
                    profile = {"crs": ds.crs, "transform": transform, "width": data.shape[1], "height": data.shape[0]}
                    if not ds.crs.is_projected or abs(transform.a * transform.e - transform.b * transform.d) == 0:
                        raise ValueError("A projected nondegenerate analysis grid is required")
                shape = (profile["height"], profile["width"])
                dest = np.zeros(shape, dtype=np.uint8 if name == "scl" else np.float32)
                # Average continuous DN to the SWIR grid. Exclude NoData before resampling.
                reproject(data, dest, src_transform=transform, src_crs=ds.crs, src_nodata=ds.nodata,
                          dst_transform=profile["transform"], dst_crs=profile["crs"], dst_nodata=0,
                          resampling=Resampling.nearest if name == "scl" else Resampling.average)
                valid_out = np.zeros(shape, dtype=np.uint8)
                reproject(valid.astype(np.uint8), valid_out, src_transform=transform, src_crs=ds.crs,
                          dst_transform=profile["transform"], dst_crs=profile["crs"], dst_nodata=0,
                          resampling=Resampling.nearest if name == "scl" else Resampling.min)
                masks[name] = valid_out > 0
                if name != "scl":
                    dest = dest * np.float32(scale) + np.float32(offset)
                arrays[name] = dest
    geom = transform_geom("EPSG:4326", profile["crs"], geometry)
    inside = geometry_mask([geom], out_shape=(profile["height"], profile["width"]),
                           transform=profile["transform"], invert=True)
    return arrays, masks, profile, inside, calibration
