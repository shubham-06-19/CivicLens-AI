"""Synthetic unit fixtures only; real image validation is recorded separately."""
import hashlib
import io
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from app.core.artifacts import LocalArtifactStore
from app.core.errors import ProcessorError
from app.domains.education.processor import run
from app.domains.education.vision import analyze


def image_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (100, 120, 140)).save(buf, "PNG")
    return buf.getvalue()


def test_quality_and_no_automated_detection():
    result = analyze(image_bytes())
    assert result["quality"]["status"] == "REVIEW"
    assert result["detection_status"] == "HUMAN_REVIEW_REQUIRED"
    assert result["automated_candidates"] == []
    assert result["embedding"] is None


def test_bad_embedding_and_corrupt_image_rejected():
    class Invalid:
        def embed(self, _):
            return np.zeros(384)
    with pytest.raises(ValueError):
        analyze(image_bytes(), Invalid())
    with pytest.raises(OSError):
        analyze(b"not an image")


def test_approved_artifact_integrity_and_report(tmp_path):
    store = LocalArtifactStore(tmp_path)
    data = image_bytes()
    ref = store.put("education-input/education/test/photo.jpg", data, "image/png", "photo")
    parameters = {"facilityOnlyApproved": True, "imageArtifact": ref.model_dump(), "facilityId": "facility",
                  "photoId": "photo", "category": "CLASSROOM", "viewpoint": "north",
                  "capturedAt": "2024-01-01T00:00:00Z", "attribution": "test", "license": "test"}
    request = SimpleNamespace(parameters=parameters, job_id="job", execution_id="execution")
    result = run(request, store)
    assert result["summary"]["image_sha256"] == hashlib.sha256(data).hexdigest()
    assert len(result["output_artifacts"]) == 2
    parameters["facilityOnlyApproved"] = False
    with pytest.raises(ProcessorError):
        run(request, store)
    parameters["facilityOnlyApproved"] = True
    (tmp_path / ref.key).write_bytes(b"tampered")
    with pytest.raises(ProcessorError):
        run(request, store)
