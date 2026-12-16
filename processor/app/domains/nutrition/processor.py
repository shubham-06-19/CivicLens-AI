"""Process an authorized stored meal image using the private artifact store."""
from __future__ import annotations

import asyncio
import json
import hashlib
import hmac
import os
from pathlib import Path

from app.core.errors import ProcessorError
from app.core.models import ArtifactRef
from .vision import analyze_image
from app.vision.civic_candidates import suggest
from app.vision.dinov2 import get_encoder as shared_encoder

def get_encoder():
    try:
        return shared_encoder()
    except (ImportError, OSError, RuntimeError):
        raise ProcessorError("NUTRITION_MODEL_UNAVAILABLE", "Pinned offline visual model is unavailable", True) from None


def run(request, store):
    params = request.parameters
    if params.get("foodOnlyConfirmed") is not True or not params.get("authorizationBasis"):
        raise ProcessorError("NUTRITION_AUTHORIZATION_REQUIRED", "Food-only authorization is required")
    try:
        ref = ArtifactRef.model_validate(params["imageArtifact"])
        secret = os.getenv("NUTRITION_SUBMISSION_KEY", "")
        message = "\n".join((str(request.job_id), str(params["observationId"]), ref.key, ref.sha256, str(ref.byte_size)))
        expected = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
        if len(secret) < 32 or not hmac.compare_digest(expected, str(params.get("submissionSignature", ""))):
            raise ProcessorError("NUTRITION_AUTHORIZATION_REQUIRED", "Nutrition submission signature is invalid")
        if not ref.key.startswith("nutrition-input/"):
            raise ValueError("invalid image scope")
        data = store.read(ref)
        result = analyze_image(data, get_encoder())
        result["candidate_analysis"] = suggest(data, "nutrition", result["quality"]["status"])
        result["visible_candidates"] = result["candidate_analysis"]["candidates"]
    except ProcessorError:
        raise
    except (KeyError, ValueError, TypeError):
        raise ProcessorError("NUTRITION_IMAGE_INVALID", "Meal image or metadata is invalid") from None
    result.update({"observation_id": params["observationId"], "service_date": params["serviceDate"],
                   "declared_menu": params["declaredMenu"], "menu_version": params["menuVersion"],
                   "attribution": params["attribution"],
                   "algorithm_id": "civiclens.meal-assisted-review", "algorithm_version": "1.0.0",
                   "status": "EXPLORATORY_ONLY"})
    report = store.put(f"{request.job_id}/nutrition/{request.execution_id}/meal-analysis.json",
                       json.dumps({k:v for k,v in result.items() if k != "embedding"}, allow_nan=False, separators=(",", ":")).encode(),
                       "application/json", "nutrition-report-" + request.execution_id)
    # Include the verified input reference so the finding can link it as evidence.
    return {"summary": result, "output_artifacts": [ref.model_dump(), report.model_dump()]}


async def process(request, context, store):
    context.check_cancelled()
    return await asyncio.to_thread(run, request, store)


def register(registry, store):
    registry.register("nutrition", "analysis", lambda request, context: process(request, context, store))
