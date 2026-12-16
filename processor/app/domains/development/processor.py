"""Development-owned processor and optional explicit registration."""
from __future__ import annotations

import asyncio
import os
import re
import tempfile
import uuid
from datetime import date
from pathlib import Path

import numpy as np
from rasterio.enums import Resampling
from rasterio.warp import reproject

from app.core.errors import ProcessorError
from app.geospatial.primitives import validate_aoi
from .acquisition import acquire, search, select_pair
from .analysis import analyze


def validate(params):
    start, end = date.fromisoformat(params["baselineDate"]), date.fromisoformat(params["eventDate"])
    if not start < end <= date.today() or (end - start).days > 1826:
        raise ValueError("Choose ordered past dates no more than five years apart")
    geom = validate_aoi(params["geometry"])
    bbox = list(geom.bounds)
    if bbox[2] - bbox[0] > 0.2 or bbox[3] - bbox[1] > 0.2:
        raise ValueError("Development AOI must span at most 0.2 degrees per direction")
    threshold = float(params.get("threshold", 0.1))
    cloud = float(params.get("maxCloudCover", 20))
    if not np.isfinite(threshold) or not 0 < threshold <= 1 or not 0 <= cloud <= 100:
        raise ValueError("Invalid spectral threshold or cloud limit")
    return start.isoformat(), end.isoformat(), bbox, threshold, cloud


def align(observation, reference):
    bands, masks, profile, inside, calibration = observation
    if all(profile[k] == reference[k] for k in ("crs", "transform", "width", "height")):
        return bands, masks
    shape = (reference["height"], reference["width"])
    out, valid = {}, {}
    for key, data in bands.items():
        dest = np.zeros(shape, dtype=data.dtype)
        reproject(data, dest, src_transform=profile["transform"], src_crs=profile["crs"],
                  dst_transform=reference["transform"], dst_crs=reference["crs"],
                  resampling=Resampling.nearest if key == "scl" else Resampling.average)
        mask = np.zeros(shape, dtype=np.uint8)
        reproject(masks[key].astype(np.uint8), mask, src_transform=profile["transform"],
                  src_crs=profile["crs"], dst_transform=reference["transform"],
                  dst_crs=reference["crs"], dst_nodata=0,
                  resampling=Resampling.nearest if key == "scl" else Resampling.min)
        out[key], valid[key] = dest, mask > 0
    return out, valid


def run(request, store):
    params = request.parameters
    start, end, bbox, threshold, cloud = validate(params)
    first, second = select_pair(search(bbox, start, cloud), search(bbox, end, cloud))
    cache_root = os.getenv("DEVELOPMENT_CACHE_ROOT")
    def cached(scene):
        if not cache_root or not re.fullmatch(r"[A-Za-z0-9_]+", scene["id"]):
            return None
        p = Path(cache_root) / scene["id"]
        return p if p.is_dir() else None
    a, b = acquire(first, bbox, params["geometry"], cached(first)), acquire(second, bbox, params["geometry"], cached(second))
    profile, inside = a[2], a[3]
    later = align(b, profile)
    scenes = []
    for f, observation in ((first, a), (second, b)):
        p = f["properties"]
        scenes.append({"id": f["id"], "datetime": p["datetime"], "platform": p.get("platform"),
                       "processingBaseline": p.get("s2:processing_baseline"),
                       "relativeOrbit": p.get("sat:relative_orbit"), "orbitState": p.get("sat:orbit_state"),
                       "cloudCoverPercent": p.get("eo:cloud_cover"), "provider": "Element 84 Earth Search",
                       "license": "Copernicus Sentinel data terms", "calibration": observation[4]})
    import json
    with tempfile.TemporaryDirectory(prefix="civiclens-development-") as temp:
        result = analyze((a[0], a[1]), later, profile, inside, scenes, temp, threshold)
        result["compatibility"] = {"samePlatformTileAndProcessingBaseline": True,
            "relativeOrbitVerified": all(s["relativeOrbit"] is not None for s in scenes)
                                     and scenes[0]["relativeOrbit"] == scenes[1]["relativeOrbit"],
            "orbitDirectionVerified": all(s["orbitState"] is not None for s in scenes)
                                      and scenes[0]["orbitState"] == scenes[1]["orbitState"],
            "daysBetween": (date.fromisoformat(end) - date.fromisoformat(start)).days,
            "note": "Same tile and platform do not establish identical illumination or season."}
        Path(temp, "analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False))
        refs = []
        for path in sorted(Path(temp).iterdir()):
            media = {".tif": "image/tiff", ".json": "application/json", ".geojson": "application/geo+json",
                     ".png": "image/png"}[path.suffix]
            key = f"{request.job_id}/development/{request.execution_id}/{path.name}"
            refs.append(store.put(key, path.read_bytes(), media, "development-" + str(uuid.uuid4())).model_dump())
    return {"domain": "development", "summary": result, "output_artifacts": refs}


async def process_development(request, context):
    from app.main import store
    try:
        return await asyncio.to_thread(run, request, store)
    except (ValueError, KeyError) as exc:
        raise ProcessorError("DEVELOPMENT_INPUT_INVALID", str(exc), False) from None


def register_development(registry):
    registry.register("development", "analysis", process_development)
