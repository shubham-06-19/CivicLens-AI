"""Signed sanitation requests using the foundation artifact and execution contracts."""
import asyncio
import hashlib
import hmac
import json
import os
from datetime import date

from shapely.geometry import shape
from app.core.errors import ProcessorError
from app.core.models import ArtifactRef
from .acquisition import fetch
from .vision import analyze, get_encoder
from app.vision.civic_candidates import suggest


def run(request, store):
    p = request.parameters
    try:
        mode = "UPLOAD" if "imageArtifact" in p else "LIVE"
        ref = ArtifactRef.model_validate(p["imageArtifact"]) if mode == "UPLOAD" else None
        digest = ref.sha256 if ref else ""
        secret = os.getenv("SANITATION_SUBMISSION_KEY", "")
        message = "\n".join((request.job_id, str(p["runId"]), mode, digest))
        expected = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
        if len(secret) < 32 or not hmac.compare_digest(expected, str(p.get("submissionSignature", ""))):
            raise ProcessorError("SANITATION_AUTHORIZATION_REQUIRED", "Signed sanitation submission required")
        if mode == "UPLOAD":
            if not ref.key.startswith("sanitation-input/") or p.get("authorizedNoPeople") is not True or not p.get("authorizationBasis"):
                raise ValueError()
            records = [({"source_id": str(p["runId"]), "captured_at": p["capturedAt"],
                         "longitude": p["longitude"], "latitude": p["latitude"], "provider": "Authorized upload",
                         "license": "AUTHORIZED_USE", "attribution": p["attribution"],
                         "authorization_basis": p["authorizationBasis"]}, store.read(ref))]
        else:
            polygon = shape(p["geometry"])
            start, end, limit = date.fromisoformat(p["startDate"]), date.fromisoformat(p["endDate"]), p["maxImages"]
            w, s, e, n = polygon.bounds
            if (polygon.geom_type not in ("Polygon", "MultiPolygon") or polygon.is_empty or not polygon.is_valid
                    or not (-180 <= w < e <= 180 and -90 <= s < n <= 90) or e-w > .5 or n-s > .5
                    or start > end or end > date.today() or (end-start).days > 3650 or type(limit) is not int or not 1 <= limit <= 25):
                raise ValueError()
            records = fetch(p["geometry"], start.isoformat(), end.isoformat(), limit)
        encoder = get_encoder()
        observations, refs = [], []
        for source, data in records:
            source_id = source["source_id"]
            if ref:
                image_ref = ref
            else:
                from .vision import inspect_image
                image = inspect_image(data)
                import io
                output = io.BytesIO()
                image.save(output, format="JPEG", quality=90)
                image_ref = store.put(f"{request.job_id}/sanitation/{request.execution_id}/{source_id}.jpg",
                                      output.getvalue(), "image/jpeg", "sanitation-image-" + source_id)
                # Hash the stored, normalized image rather than the provider response.
                features = analyze(output.getvalue(), encoder)
            features = analyze(data, encoder) if ref else features
            candidate_data = data if ref else output.getvalue()
            features["candidate_analysis"] = suggest(candidate_data, "sanitation", features["quality"]["status"])
            refs.append(image_ref.model_dump())
            observations.append({**source, **features, "image_key": image_ref.key})
        summary = {"domain": "sanitation", "run_id": str(p["runId"]), "status": "EXPLORATORY_ONLY",
                   "algorithm": "sanitation-assisted-review", "version": "1.0.0", "observations": observations,
                   "limitations": ["No automated waste detection is validated.",
                                   "Camera position does not locate waste; image content and priority require review.",
                                   "No disease, chemical hazard or waste quantity is inferred."]}
        safe = {**summary, "observations": [{k: v for k, v in o.items() if k != "embedding"} for o in observations]}
        report = store.put(f"{request.job_id}/sanitation/{request.execution_id}/analysis.json",
                           json.dumps(safe, allow_nan=False, sort_keys=True).encode(), "application/json", "sanitation-report")
        refs.append(report.model_dump())
        return {"summary": summary, "output_artifacts": refs}
    except ProcessorError:
        raise
    except (KeyError, TypeError, ValueError):
        raise ProcessorError("SANITATION_REQUEST_INVALID", "Invalid sanitation image or request") from None
    except (ImportError, OSError, RuntimeError):
        raise ProcessorError("SANITATION_MODEL_UNAVAILABLE", "Pinned offline visual model unavailable", True) from None


async def process(request, context, store):
    context.check_cancelled()
    return await asyncio.to_thread(run, request, store)


def register(registry, store):
    registry.register("sanitation", "analysis", lambda request, context: process(request, context, store))
