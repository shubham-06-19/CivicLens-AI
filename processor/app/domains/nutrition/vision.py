"""Food-only image quality and similarity helpers. No food classifier is implied."""
from __future__ import annotations

import hashlib
import io
import re
import time
from pathlib import Path

import imagehash
import numpy as np
from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError

MODEL_ID = "facebook/dinov2-small"
MODEL_REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
MODEL_LICENSE = "Apache-2.0"
MAX_PIXELS = 16_000_000


def inspect_image(data: bytes) -> tuple[Image.Image, dict]:
    """Decode bounded JPEG/PNG input and return a metadata-free RGB image."""
    if not data or len(data) > 10 * 1024 * 1024:
        raise ValueError("Image must be between 1 byte and 10 MiB")
    try:
        with Image.open(io.BytesIO(data)) as source:
            if source.format not in ("JPEG", "PNG") or source.width * source.height > MAX_PIXELS:
                raise ValueError("Only JPEG or PNG images up to 16 megapixels are accepted")
            if min(source.size) < 32:
                raise ValueError("Image dimensions must be at least 32 pixels")
            source.load()
            image = ImageOps.exif_transpose(source).convert("RGB")
            # Copy pixels into a new image so metadata is never propagated.
            clean = Image.new("RGB", image.size)
            clean.paste(image)
            return clean, {"width": clean.width, "height": clean.height}
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise ValueError("Image is corrupt or unsupported") from exc


def quality(image: Image.Image) -> dict:
    sample = image.convert("L").resize((128, 128))
    pixels = np.asarray(sample, dtype=np.float32)
    edge = np.asarray(sample.filter(ImageFilter.FIND_EDGES), dtype=np.float32)[2:-2, 2:-2]
    brightness, detail = float(pixels.mean()), float(edge.std())
    reasons = []
    if brightness < 25 or brightness > 230:
        reasons.append("extreme_brightness")
    if detail < 8:
        reasons.append("low_edge_detail")
    return {"status": "REVIEW" if reasons else "USABLE_FOR_REVIEW", "reasons": reasons,
            "mean_grayscale": brightness, "edge_std": detail,
            "limitations": "Heuristic image quality only; cannot verify food, consent or absence of people."}


def analyze_image(data: bytes, encoder=None) -> dict:
    image, dimensions = inspect_image(data)
    started = time.monotonic()
    vector = encoder.embed(image) if encoder else None
    if vector is not None:
        vector = np.asarray(vector, dtype=np.float32)
        if vector.shape != (384,) or not np.isfinite(vector).all() or not np.isclose(np.linalg.norm(vector), 1, atol=1e-5):
            raise ValueError("Invalid DINOv2 embedding")
    return {"image_sha256": hashlib.sha256(data).hexdigest(), "phash": str(imagehash.phash(image)),
            **dimensions, "quality": quality(image), "recognition_status": "HUMAN_REVIEW_REQUIRED",
            "visible_candidates": [], "recognition_confidence": None,
            "embedding": vector.tolist() if vector is not None else None,
            "embedding_model": {"id": MODEL_ID, "revision": MODEL_REVISION, "license": MODEL_LICENSE,
                                "status": "VERIFIED" if vector is not None else "UNAVAILABLE"},
            "embedding_seconds": round(time.monotonic() - started, 4),
            "limitations": ["Food categories require human review. DINOv2 provides similarity features only.",
                            "Photographs cannot establish consumption, safety, nutrition or health."]}


class DINOv2Encoder:
    """CPU only, pinned and offline. Instantiate only when the local model cache is configured."""
    def __init__(self):
        import torch
        from transformers import AutoImageProcessor, AutoModel
        torch.set_num_threads(1)
        self.torch = torch
        self.preprocessor = AutoImageProcessor.from_pretrained(MODEL_ID, revision=MODEL_REVISION, local_files_only=True)
        self.model = AutoModel.from_pretrained(MODEL_ID, revision=MODEL_REVISION, local_files_only=True).to("cpu").eval()

    def embed(self, image: Image.Image) -> np.ndarray:
        inputs = self.preprocessor(images=image, return_tensors="pt")
        with self.torch.inference_mode():
            vector = self.model(**inputs).last_hidden_state[:, 0, :]
            return self.torch.nn.functional.normalize(vector, p=2, dim=1)[0].cpu().numpy()
