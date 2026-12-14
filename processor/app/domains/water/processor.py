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
from app.domains.water.analysis import analyze_arrays, compare_masks, align_categorical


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
    selected = [scenes[0]] if len(scenes) == 1 else [scenes[0], scenes[-1]]
    threshold = float(params.get("threshold", 0.0))
    job_id = request.job_id
    observations, summaries, masks, profiles, profile = [], [], [], [], None
    with tempfile.TemporaryDirectory(prefix="civiclens-water-") as temp:
        root = Path(temp)
        for index, feature in enumerate(selected):
            request_context = request
            acquired = acquire_scene(feature, bbox, geometry)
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
        latest_scene = selected[-1].get("properties", {})
        result: dict[str, Any] = {"domain": "water", "status": "exploratory",
                                  "algorithmId": "sentinel2-ndwi", "algorithmVersion": "1.0.0",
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
