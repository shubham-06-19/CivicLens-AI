"""Exercise the Education processor with the locally licensed validation photograph."""
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "processor"))
from app.core.artifacts import LocalArtifactStore
from app.domains.education.processor import run


def main():
    if any(os.getenv(k) != "1" for k in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")) or os.getenv("EDUCATION_DINO_ENABLED") != "true":
        raise SystemExit("Enable offline mode and EDUCATION_DINO_ENABLED=true")
    root = Path(__file__).parent / "output"
    data = (root / "empty-classroom.jpg").read_bytes()
    store = LocalArtifactStore(root / "processor-artifacts")
    ref = store.put("education-input/education/validation/classroom.jpg", data, "image/jpeg", "validation-image")
    params = {"facilityOnlyApproved": True, "imageArtifact": ref.model_dump(), "facilityId": "validation-fixture",
              "photoId": "validation-photo", "category": "CLASSROOM", "viewpoint": "source-view",
              "capturedAt": "2019-01-18", "attribution": "Saral Shots", "license": "CC0-1.0",
              "sourceUrl": "https://commons.wikimedia.org/wiki/File:Empty_class_room.jpg"}
    started = time.monotonic()
    result = run(SimpleNamespace(parameters=params, job_id="validation-job", execution_id="validation-execution"), store)
    elapsed = time.monotonic() - started
    assert result["summary"]["image_sha256"] == hashlib.sha256(data).hexdigest()
    assert result["summary"]["embedding_model"]["status"] == "VERIFIED"
    for artifact in result["output_artifacts"]:
        store.read(__import__("app.core.models", fromlist=["ArtifactRef"]).ArtifactRef.model_validate(artifact))
    print(json.dumps({"status": "PASS", "artifact_count": len(result["output_artifacts"]),
                      "embedding_dimensions": len(result["summary"]["embedding"]),
                      "seconds": round(elapsed, 4)}, allow_nan=False))


if __name__ == "__main__":
    main()
