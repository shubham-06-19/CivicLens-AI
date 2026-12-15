"""Process an authorized stored meal image using the private artifact store."""
from __future__ import annotations

import asyncio
import json
import hashlib
import hmac
import os
import threading
from pathlib import Path

from app.core.errors import ProcessorError
from app.core.models import ArtifactRef
from .vision import DINOv2Encoder, analyze_image

_encoder = None
_encoder_lock = threading.Lock()


def get_encoder():
    global _encoder
    if os.getenv("NUTRITION_DINO_ENABLED", "false").lower() != "true":
        return None
    with _encoder_lock:
        if _encoder is None:
            try:
                _encoder = DINOv2Encoder()
            except (ImportError, OSError, RuntimeError):
                raise ProcessorError("NUTRITION_MODEL_UNAVAILABLE", "Pinned offline visual model is unavailable", True) from None
    return _encoder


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
    except ProcessorError:
        raise
    except (KeyError, ValueError, TypeError):
        raise ProcessorError("NUTRITION_IMAGE_INVALID", "Meal image or metadata is invalid") from None
    result.update({"observation_id": params["observationId"], "service_date": params["serviceDate"],
                   "declared_menu": params["declaredMenu"], "menu_version": params["menuVersion"],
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
