"""Bounded image inspection and offline similarity features, not waste detection."""
import hashlib
import io
import threading
import time
import os

import imagehash
from app.vision.inference_guard import inference_slot
import numpy as np
from PIL import Image, ImageFilter

MODEL = "facebook/dinov2-small"
REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
_lock = threading.Lock()
_encoder = None


def inspect_image(data):
    if not data or len(data) > 10 * 1024 * 1024:
        raise ValueError("Image exceeds size limits")
    try:
        with Image.open(io.BytesIO(data)) as source:
            if source.format not in ("JPEG", "PNG", "WEBP") or min(source.size) < 32 or source.width * source.height > 16_000_000:
                raise ValueError("Unsupported image dimensions or format")
            image = source.convert("RGB")
            image.load()
    except (OSError, Image.DecompressionBombError):
        raise ValueError("Corrupt image") from None
    return image


class Encoder:
    def __init__(self):
        from app.vision.checkpoint import verify_dino
        verify_dino()
        import torch
        from transformers import AutoImageProcessor, AutoModel
        torch.set_num_threads(1)
        self.torch = torch
        self.processor = AutoImageProcessor.from_pretrained(MODEL, revision=REVISION, local_files_only=True, trust_remote_code=False)
        self.model = AutoModel.from_pretrained(MODEL, revision=REVISION, local_files_only=True, trust_remote_code=False, use_safetensors=True).to("cpu").eval()

    def embed(self, image):
        inputs = self.processor(images=image, return_tensors="pt")
        with inference_slot(), self.torch.inference_mode():
            vector = self.model(**inputs).last_hidden_state[:, 0, :]
            return self.torch.nn.functional.normalize(vector, p=2, dim=1)[0].cpu().numpy()


def get_encoder():
    global _encoder
    if os.getenv("SANITATION_DINO_ENABLED", "false").lower() != "true":
        return None
    with _lock:
        if _encoder is None:
            _encoder = Encoder()
        return _encoder


def analyze(data, encoder=None):
    image = inspect_image(data)
    sample = np.asarray(image.convert("L").resize((128, 128)), dtype=np.float32)
    edges = np.asarray(image.convert("L").resize((128, 128)).filter(ImageFilter.FIND_EDGES), dtype=np.float32)[2:-2, 2:-2]
    brightness, detail = float(sample.mean()), float(edges.std())
    reasons = []
    if min(image.size) < 128:
        reasons.append("low_resolution")
    if brightness < 25 or brightness > 230:
        reasons.append("extreme_exposure")
    if detail < 8:
        reasons.append("low_edge_detail")
    start = time.monotonic()
    vector = None
    if encoder:
        v = np.asarray(encoder.embed(image), dtype=np.float32)
        if v.shape != (384,) or not np.isfinite(v).all() or not np.isclose(np.linalg.norm(v), 1, atol=1e-5):
            raise ValueError("Invalid embedding")
        vector = v.tolist()
    return {"sha256": hashlib.sha256(data).hexdigest(), "phash": str(imagehash.phash(image)),
            "width": image.width, "height": image.height, "embedding": vector,
            "quality": {"status": "REVIEW" if reasons else "USABLE_FOR_REVIEW", "reasons": reasons,
                        "mean_grayscale": brightness, "edge_std": detail},
            "model": {"id": MODEL, "revision": REVISION, "license": "Apache-2.0",
                      "status": "VERIFIED" if vector is not None else "UNAVAILABLE"},
            "embedding_seconds": round(time.monotonic() - start, 4),
            "detection_status": "HUMAN_REVIEW_REQUIRED"}
