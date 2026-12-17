"""Optional, offline OWL-ViT suggestions for human review. Scores are not probabilities."""
from __future__ import annotations

import hashlib
import io
import os
import threading
from pathlib import Path

from PIL import Image, ImageOps
from app.vision.inference_guard import inference_slot

MODEL_ID = "google/owlvit-base-patch32"
REVISION = "cbc355fb364588351c5d51c7f74465e8e7ec6f72"
WEIGHTS_SHA256 = "4dbe0399f0b7d7c8dddf1535a98769cc30743bebc877aea681998c8d984ce52b"
PROMPTS = {
    "roads": ("pothole in road", "crack in road", "damaged road surface"),
    "nutrition": ("cooked rice", "roti flatbread", "lentil dal", "vegetable curry", "idli", "dosa"),
    "sanitation": ("litter on ground", "pile of garbage", "overflowing garbage bin"),
    "education": ("crack in wall", "broken window", "damaged ceiling", "broken classroom door"),
}
REVIEW_TYPES = {
    "roads": ("POTHOLE", "CRACKING", "SURFACE_DETERIORATION"),
    "nutrition": ("RICE", "ROTI", "DAL", "VEGETABLE_CURRY", "IDLI", "DOSA"),
    "sanitation": ("WASTE_ACCUMULATION", "WASTE_ACCUMULATION", "OVERFLOWING_BIN"),
    "education": ("CRACK", "MISSING_OR_BROKEN_FIXTURE", "VISIBLE_DAMAGE", "MISSING_OR_BROKEN_FIXTURE"),
}
_lock = threading.Lock()
_detector = None


def _verify_weights(directory: Path) -> None:
    digest = hashlib.sha256()
    with (directory / "model.safetensors").open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != WEIGHTS_SHA256:
        raise ValueError("Unexpected OWL-ViT checkpoint checksum")


class OwlViTDetector:
    """Loads one pinned checkpoint on CPU; never resolves remote files."""

    def __init__(self, directory: Path):
        _verify_weights(directory)
        import torch
        from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection

        self.torch = torch
        torch.set_num_threads(1)
        self.processor = AutoProcessor.from_pretrained(str(directory), local_files_only=True, trust_remote_code=False)
        self.model = AutoModelForZeroShotObjectDetection.from_pretrained(
            str(directory), local_files_only=True, trust_remote_code=False, use_safetensors=True
        ).to("cpu").eval()

    def detect(self, image, domain, threshold):
        prompts = PROMPTS[domain]
        inputs = self.processor(text=[list(prompts)], images=image, return_tensors="pt")
        with self.torch.inference_mode():
            outputs = self.model(**inputs)
            sizes = self.torch.tensor([[image.height, image.width]])
            result = self.processor.post_process_object_detection(
                outputs=outputs, threshold=threshold, target_sizes=sizes
            )[0]
        candidates = []
        for score, label, box in zip(result["scores"].tolist(), result["labels"].tolist(), result["boxes"].tolist()):
            x1, y1, x2, y2 = box
            normalized = [max(0., min(1., x1 / image.width)), max(0., min(1., y1 / image.height)),
                          max(0., min(1., x2 / image.width)), max(0., min(1., y2 / image.height))]
            if normalized[0] < normalized[2] and normalized[1] < normalized[3]:
                left, top, right, bottom = normalized
                candidates.append({"label": prompts[label], "type": REVIEW_TYPES[domain][label], "score": score,
                                   "box": {"x": left, "y": top, "width": right - left, "height": bottom - top}})
        return sorted(candidates, key=lambda item: item["score"], reverse=True)[:8]


def _get_detector(directory):
    global _detector
    with _lock:
        if _detector is None:
            _detector = OwlViTDetector(Path(directory))
        return _detector


def suggest(data: bytes, domain: str, quality_status: str, detector=None, threshold=None) -> dict:
    """Return review candidates only. Disabled or unavailable models abstain safely."""
    if domain not in PROMPTS:
        raise ValueError("Unsupported visual domain")
    if threshold is None:
        threshold = float(os.getenv("CIVICLENS_OWL_THRESHOLD", "0.15"))
    if not 0 < threshold < 1:
        raise ValueError("Threshold must be between zero and one")
    result = {"model_id": MODEL_ID, "revision": REVISION, "weights_sha256": WEIGHTS_SHA256,
              "license": "Apache-2.0", "score_type": "uncalibrated_detection_score",
              "threshold": threshold, "status": "ABSTAINED", "reason": None,
              "review_required": True, "candidates": []}
    if quality_status != "USABLE_FOR_REVIEW":
        result["reason"] = "image_quality"
        return result
    directory = os.getenv("CIVICLENS_OWL_MODEL_DIR")
    if detector is None and not directory:
        result["reason"] = "model_not_configured"
        return result
    if not data or len(data) > 10 * 1024 * 1024:
        result["reason"] = "invalid_image"
        return result
    try:
        with Image.open(io.BytesIO(data)) as source:
            if min(source.size) < 32 or source.width * source.height > 16_000_000:
                raise ValueError("Image dimensions outside bounds")
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.load()
        # The shared slot also coordinates with the local language model service.
        with inference_slot():
            detector = detector or _get_detector(directory)
            with _lock:
                candidates = detector.detect(image, domain, threshold)
    except (ImportError, OSError, RuntimeError, ValueError):
        result["reason"] = "model_or_image_unavailable"
        return result
    result.update(status="REVIEW_REQUIRED" if candidates else "ABSTAINED",
                  reason=None if candidates else "no_candidates_above_threshold", candidates=candidates)
    return result
