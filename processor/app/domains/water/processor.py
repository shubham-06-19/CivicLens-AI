"""Water processing operation registered by the Water-owned bootstrap."""
from __future__ import annotations

import asyncio
import json
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.domains.water.acquisition import search_catalogue, acquire_scene
from app.domains.water.analysis import (
    analyze_arrays, compare_masks, align_categorical, make_valid_mask, reflectance,
    calculate_ndwi, pixel_area,
)


def candidate_shortlist(scenes, limit=4, bbox=None):
    """Bound window reads while sampling the requested time span."""
    if limit < 2:
        raise ValueError("Shortlist limit must be at least two")
    from shapely.geometry import box, shape
    area = box(*bbox) if bbox is not None else None
    def rank(scene):
        props = scene.get("properties", {})
        coverage = 0.0
        if area is not None:
            try:
                footprint = shape(scene["geometry"]) if scene.get("geometry") else box(*scene["bbox"])
                coverage = footprint.intersection(area).area / area.area
            except (KeyError, ValueError, TypeError):
                pass
        return (coverage, -float(props.get("eo:cloud_cover", 100)))
    by_day = {}
    for scene in scenes:
        props = scene.get("properties", {})
        stamp = props.get("datetime", "")
        if not stamp:
            continue
        day = stamp[:10]
        if day not in by_day or rank(scene) > rank(by_day[day]):
            by_day[day] = scene
    ordered = [by_day[k] for k in sorted(by_day)]
    if len(ordered) <= limit:
        return ordered
    indices = sorted({round(i * (len(ordered) - 1) / (limit - 1)) for i in range(limit)})
    return [ordered[i] for i in indices]


def observation_validity(acquired):
    valid = make_valid_mask(acquired["green_mask"], acquired["nir_mask"], acquired["scl"], acquired["scl_mask"])
    green = reflectance(acquired["green"], acquired["green_scale"], acquired["green_offset"])
    nir = reflectance(acquired["nir"], acquired["nir_scale"], acquired["nir_offset"])
    return calculate_ndwi(green, nir, valid)[1]


def choose_observations(acquisitions):
    """Prefer actual common valid area on the earlier grid, with time span as tie-breaker."""
    import numpy as np
    from rasterio.enums import Resampling
    from rasterio.warp import reproject
    from itertools import combinations
    from datetime import date
    if not acquisitions:
        raise ValueError("No usable Water observations")
    masks = [observation_validity(a) for a in acquisitions]
    best, best_score = None, None
    for i, j in combinations(range(len(acquisitions)), 2):
        a, b = acquisitions[i], acquisitions[j]
        p, q = a["profile"], b["profile"]
        if not p["crs"].is_projected or not q["crs"].is_projected:
            raise ValueError("Water coverage selection requires projected grids")
        aligned = np.zeros(masks[i].shape, dtype=np.uint8)
        reproject(masks[j].astype(np.uint8), aligned, src_transform=q["transform"], src_crs=q["crs"],
                  dst_transform=p["transform"], dst_crs=p["crs"], dst_nodata=0, resampling=Resampling.nearest)
        common = masks[i] & (aligned > 0)
        span = (date.fromisoformat(b["scene"]["datetime"][:10]) -
                date.fromisoformat(a["scene"]["datetime"][:10])).days
        score = (int(common.sum()) * pixel_area(p["transform"]), span)
        if span > 0 and score[0] > 0 and (best_score is None or score > best_score):
            best, best_score = (i, j), score
    if len(acquisitions) == 1:
        if not masks[0].any():
            raise ValueError("Water observation has no valid pixels")
        return [acquisitions[0]], {"candidate_count": 1, "common_valid_area_m2": None}
    if best is None:
        raise ValueError("No chronologically distinct observations with common valid Water coverage")
    return [acquisitions[i] for i in best], {"candidate_count": len(acquisitions),
                                             "common_valid_area_m2": best_score[0]}


def _run(request: Any, store: Any) -> dict[str, Any]:
    params = request.parameters
    bbox = params.get("bbox")
    geometry = params.get("geometry")
    if not isinstance(bbox, list) or not isinstance(geometry, dict):
        raise ValueError("Water analysis requires a WGS84 AOI geometry and bounding box")
    scenes = search_catalogue(bbox, params["startDate"], params["endDate"],
                              float(params.get("maxCloudCover", 20)), int(params.get("maxScenes", 20)))
    if not scenes:
        raise ValueError("No Sentinel-2 L2A observations meet the requested date, AOI, and cloud constraints")
    shortlist = candidate_shortlist(scenes, bbox=bbox)
    if not shortlist:
        raise ValueError("No dated Water observations")
    selected, selection = choose_observations([acquire_scene(f, bbox, geometry) for f in shortlist])
    threshold = float(params.get("threshold", 0.0))
    job_id = request.job_id
    observations, summaries, masks, profiles, profile = [], [], [], [], None
    with tempfile.TemporaryDirectory(prefix="civiclens-water-") as temp:
        root = Path(temp)
        for index, acquired in enumerate(selected):
            scene = acquired["scene"]
            output = root / f"observation-{index}"
            summary = analyze_arrays(acquired["green"], acquired["nir"], acquired["scl"],
                                     acquired["green_mask"], acquired["nir_mask"], acquired["scl_mask"],
                                     acquired["profile"], acquired["green_scale"], acquired["green_offset"],
                                     acquired["nir_scale"], acquired["nir_offset"], scene, output, threshold)
            observations.append({"scene_id": scene["scene_id"], "datetime": scene["datetime"],
                                 "provider": scene["provider"], "license": scene["license"],
                                 "cloud_cover_percent": scene["cloud_cover_percent"],
                                 "collection": scene["collection"]})
            summaries.append(summary)
            import rasterio
            with rasterio.open(output / "water-mask.tif") as mask_dataset:
                masks.append(mask_dataset.read(1))
                profiles.append(mask_dataset.profile.copy())
            if index == len(selected) - 1:
                profile = acquired["profile"]
                for path in sorted(output.iterdir()):
                    if path.is_file():
                        key = f"{job_id}/water/{datetime.now(timezone.utc).year}/{request.execution_id}/{path.name}"
                        ref = store.put(key, path.read_bytes(), _media_type(path), f"water-{uuid.uuid4()}")
                        scene.setdefault("artifact_refs", []).append(ref.model_dump())
        result: dict[str, Any] = {"domain": "water", "status": "exploratory",
                                  "algorithmId": "sentinel2-ndwi", "algorithmVersion": "1.2.0",
                                  "sceneSelection": selection,
                                  "threshold": threshold, "summary": summaries[-1],
                                  "observations": observations,
                                  "artifacts": scene.get("artifact_refs", []),
                                  "dateRange": {"start": params["startDate"], "end": params["endDate"]}}
        if len(masks) == 2:
            comparison_dir = root / "comparison"
            compare_profile = profiles[0]
            if (profiles[0]["crs"] != profiles[1]["crs"] or profiles[0]["transform"] != profiles[1]["transform"]
                    or profiles[0]["width"] != profiles[1]["width"] or profiles[0]["height"] != profiles[1]["height"]):
                masks[1] = align_categorical(masks[1], profiles[1], profiles[0])
            comparison = compare_masks(masks[0], masks[1], compare_profile, observations, comparison_dir, threshold)
            result["comparison"] = comparison
            for path in sorted(comparison_dir.iterdir()):
                key = f"{job_id}/water/{datetime.now(timezone.utc).year}/{request.execution_id}/{path.name}"
                ref = store.put(key, path.read_bytes(), _media_type(path), f"water-{uuid.uuid4()}")
                result["artifacts"].append(ref.model_dump())
        return {"output_artifacts": result.pop("artifacts"), **result}


def _media_type(path: Path) -> str:
    return {".tif": "image/tiff", ".geojson": "application/geo+json", ".json": "application/json",
            ".png": "image/png"}.get(path.suffix.lower(), "application/octet-stream")


async def process_water(request: Any, context: Any) -> dict[str, Any]:
    from app.main import store
    return await asyncio.to_thread(_run, request, store)
