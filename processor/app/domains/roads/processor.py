"""Road analysis plugin using the shared artifact store and job contract."""
from __future__ import annotations

import asyncio
import json
import os
from datetime import date
from pathlib import Path

from shapely.geometry import shape
from app.core.errors import ProcessorError
from .acquisition import fetch_mapillary, read_cache
from .analysis import analyze


def validate(parameters):
    try:
        start = date.fromisoformat(parameters["startDate"])
        end = date.fromisoformat(parameters["endDate"])
        limit = parameters.get("maxImages", 20)
        mode = parameters.get("sourceMode", "CACHE")
        geometry = parameters["geometry"]
        polygon = shape(geometry)
        west, south, east, north = polygon.bounds
        if (end < start or end > date.today() or (end - start).days > 3650
                or type(limit) is not int or not 1 <= limit <= 25 or mode not in ("CACHE", "LIVE")
                or polygon.geom_type not in ("Polygon", "MultiPolygon") or polygon.is_empty or not polygon.is_valid
                or not (-180 <= west < east <= 180 and -90 <= south < north <= 90)
                or east - west > 0.5 or north - south > 0.5):
            raise ValueError()
        return geometry, start.isoformat(), end.isoformat(), limit, mode
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ProcessorError("ROADS_REQUEST_INVALID", "Invalid Roads AOI, date range, source mode or image limit") from None


def run(parameters, job_id, execution_id, store):
    geometry, start, end, limit, mode = validate(parameters)
    records = (read_cache(Path(os.getenv("ROADS_INPUT_ROOT", "/var/lib/civiclens/roads-cache")),
                          geometry, start, end, limit) if mode == "CACHE"
               else fetch_mapillary(geometry, start, end, limit))
    result = analyze(records)
    result["source_mode"] = mode
    result["request"] = {"startDate": start, "endDate": end, "maxImages": limit}
    refs = []
    for observation, (_, data) in zip(result["observations"], records):
        key = f"{job_id}/roads/{execution_id}/{observation['image_id']}.jpg"
        # The provider thumbnails are JPEG in the verified sample. Use the actual format for live assets.
        import io
        from PIL import Image
        with Image.open(io.BytesIO(data)) as image:
            media, extension = {"JPEG": ("image/jpeg", "jpg"), "PNG": ("image/png", "png"),
                                "WEBP": ("image/webp", "webp")}[image.format]
        key = f"{job_id}/roads/{execution_id}/{observation['image_id']}.{extension}"
        ref = store.put(key, data, media, f"roads-{execution_id}-{observation['image_id']}")
        refs.append(ref.model_dump())
        observation["image_artifact_key"] = key
    payload = json.dumps(result, allow_nan=False, sort_keys=True).encode()
    refs.append(store.put(f"{job_id}/roads/{execution_id}/analysis.json", payload, "application/json",
                          f"roads-{execution_id}-summary").model_dump())
    return {"summary": result, "output_artifacts": refs}


async def roads_analysis(request, context):
    from app.main import store
    context.check_cancelled()
    return await asyncio.to_thread(run, request.parameters, request.job_id, request.execution_id, store)


def register(registry):
    """Foundation owner calls this from the processor bootstrap."""
    registry.register("roads", "analysis", roads_analysis)
