"""Facility-photo quality and similarity. No person or defect recognition."""
from __future__ import annotations

import hashlib
import io
import time

import imagehash
from app.vision.inference_guard import inference_slot
import numpy as np
from PIL import Image, ImageFilter, ImageOps

MODEL_ID = "facebook/dinov2-small"
MODEL_REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
MODEL_LICENSE = "Apache-2.0"


def analyze(data: bytes, encoder=None) -> dict:
    if not data or len(data) > 10 * 1024 * 1024:
        raise ValueError("Image exceeds bounds")
    with Image.open(io.BytesIO(data)) as source:
        if source.format not in ("JPEG", "PNG") or min(source.size) < 32 or source.width * source.height > 16_000_000:
            raise ValueError("Unsupported image")
        source.load()
        image = ImageOps.exif_transpose(source).convert("RGB")
    gray = image.convert("L").resize((128, 128))
    brightness = float(np.asarray(gray).mean())
    edges = float(np.asarray(gray.filter(ImageFilter.FIND_EDGES), dtype=np.float32)[2:-2, 2:-2].std())
    reasons = []
    if brightness < 25 or brightness > 230:
        reasons.append("extreme_brightness")
    if edges < 8:
        reasons.append("low_edge_detail")
    started = time.monotonic()
    vector = np.asarray(encoder.embed(image), dtype=np.float32) if encoder else None
    if vector is not None and (vector.shape != (384,) or not np.isfinite(vector).all()
                               or not np.isclose(np.linalg.norm(vector), 1, atol=1e-5)):
        raise ValueError("Invalid embedding")
    return {"image_sha256": hashlib.sha256(data).hexdigest(), "phash": str(imagehash.phash(image)),
            "width": image.width, "height": image.height,
            "quality": {"status": "REVIEW" if reasons else "USABLE_FOR_REVIEW", "reasons": reasons,
                        "mean_luminance": brightness, "edge_std": edges},
            "embedding": vector.tolist() if vector is not None else None,
            "embedding_model": {"id": MODEL_ID, "revision": MODEL_REVISION, "license": MODEL_LICENSE,
                                "status": "VERIFIED" if vector is not None else "UNAVAILABLE"},
            "embedding_seconds": round(time.monotonic() - started, 4),
            "detection_status": "HUMAN_REVIEW_REQUIRED", "automated_candidates": []}


class OfflineEncoder:
    """Pinned CPU-only inference. Never contacts the model hub."""
    def __init__(self):
        from app.vision.checkpoint import verify_dino
        verify_dino()
        import torch
        from transformers import AutoImageProcessor, AutoModel
        torch.set_num_threads(1)
        self.torch = torch
        self.preprocessor = AutoImageProcessor.from_pretrained(MODEL_ID, revision=MODEL_REVISION, local_files_only=True, trust_remote_code=False)
        self.model = AutoModel.from_pretrained(MODEL_ID, revision=MODEL_REVISION, local_files_only=True, trust_remote_code=False, use_safetensors=True).to("cpu").eval()

    def embed(self, image):
        inputs = self.preprocessor(images=image, return_tensors="pt")
        with inference_slot(), self.torch.inference_mode():
            vector = self.model(**inputs).last_hidden_state[:, 0, :]
            return self.torch.nn.functional.normalize(vector, p=2, dim=1)[0].cpu().numpy()
