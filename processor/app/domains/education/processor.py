"""Education inspection plugin. Input references are supplied by the authorized backend."""
from __future__ import annotations

import asyncio
import json
import os
import threading

from app.core.errors import ProcessorError
from app.core.models import ArtifactRef
from .vision import OfflineEncoder, analyze
from app.vision.civic_candidates import suggest

_encoder = None
_lock = threading.Lock()


def encoder():
    global _encoder
    if os.getenv("EDUCATION_DINO_ENABLED", "false").lower() != "true":
        return None
    with _lock:
        if _encoder is None:
            try:
                _encoder = OfflineEncoder()
            except (ImportError, OSError, RuntimeError):
                raise ProcessorError("EDUCATION_MODEL_UNAVAILABLE", "Pinned offline visual model unavailable", True) from None
    return _encoder


def run(request, store):
    p = request.parameters
    if p.get("facilityOnlyApproved") is not True:
        raise ProcessorError("EDUCATION_AUTHORIZATION_REQUIRED", "Approved facility-only image required")
    try:
        ref = ArtifactRef.model_validate(p["imageArtifact"])
        if not ref.key.startswith("education-input/education/"):
            raise ValueError("Invalid input scope")
        data = store.read(ref)
        result = analyze(data, encoder())
        result["candidate_analysis"] = suggest(data, "education", result["quality"]["status"])
        result["automated_candidates"] = result["candidate_analysis"]["candidates"]
        for field in ("facilityId", "photoId", "category", "viewpoint", "capturedAt", "attribution", "license", "sourceUrl"):
            result[field] = p.get(field)
        if not all(result.get(k) for k in ("facilityId", "photoId", "category", "viewpoint", "capturedAt", "attribution", "license")):
            raise ValueError("Missing provenance")
    except ProcessorError:
        raise
    except (KeyError, TypeError, ValueError, OSError):
        raise ProcessorError("EDUCATION_IMAGE_INVALID", "Invalid facility photograph or metadata") from None
    result.update({"domain": "education", "status": "EXPLORATORY_ONLY"})
    report = store.put(f"{request.job_id}/education/{request.execution_id}/inspection.json",
                       json.dumps(result, allow_nan=False, sort_keys=True).encode(), "application/json",
                       "education-report-" + request.execution_id)
    return {"summary": result, "output_artifacts": [ref.model_dump(), report.model_dump()]}


def register(registry, store):
    async def process(request, context):
        context.check_cancelled()
        return await asyncio.to_thread(run, request, store)
    registry.register("education", "analysis", process)
