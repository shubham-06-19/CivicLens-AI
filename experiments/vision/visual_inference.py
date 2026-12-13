"""Reusable CPU DINOv2 embeddings and exact/perceptual duplicate utilities."""
from __future__ import annotations

import hashlib
from pathlib import Path

import imagehash
import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModel


MODEL_ID = "facebook/dinov2-small"
MODEL_REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"


class DINOv2CPUEncoder:
    """Frozen DINOv2-S/14 image encoder, pinned to an immutable HF revision."""

    def __init__(self, local_files_only: bool = False):
        torch.set_num_threads(1)
        self.processor = AutoImageProcessor.from_pretrained(
            MODEL_ID, revision=MODEL_REVISION, local_files_only=local_files_only
        )
        self.model = AutoModel.from_pretrained(
            MODEL_ID, revision=MODEL_REVISION, local_files_only=local_files_only
        )
        self.model.to(torch.device("cpu"))
        self.model.eval()

    def embed(self, image_path: str | Path) -> np.ndarray:
        validate_image_input(image_path)
        with Image.open(image_path) as image:
            image = image.convert("RGB")
            inputs = self.processor(images=image, return_tensors="pt")
        inputs = {key: value.to("cpu") for key, value in inputs.items()}
        with torch.inference_mode():
            output = self.model(**inputs)
            # DINOv2 CLS embedding is the global image representation.
            vector = output.last_hidden_state[:, 0, :]
            vector = torch.nn.functional.normalize(vector, p=2, dim=1)
        return validate_embedding(vector[0].cpu().numpy(), expected_dimensions=384)


def validate_image_input(image_path: str | Path) -> None:
    path = Path(image_path)
    if not path.is_file():
        raise ValueError("image input must be an existing file")
    try:
        with Image.open(path) as image:
            image.verify()
    except Exception as exc:
        raise ValueError("image input is not a readable image ({})".format(type(exc).__name__)) from None


def validate_embedding(embedding: np.ndarray, expected_dimensions: int = 384) -> np.ndarray:
    vector = np.asarray(embedding, dtype=np.float32)
    if vector.shape != (expected_dimensions,) or not np.isfinite(vector).all():
        raise ValueError("embedding must be a finite vector of {} values".format(expected_dimensions))
    norm = float(np.linalg.norm(vector))
    if not np.isclose(norm, 1.0, atol=1e-5):
        raise ValueError("embedding must be L2-normalized")
    return vector


def cosine_similarity_matrix(embeddings: np.ndarray) -> np.ndarray:
    values = np.asarray(embeddings, dtype=np.float32)
    if values.ndim != 2 or values.shape[0] == 0 or not np.isfinite(values).all():
        raise ValueError("embeddings must be a non-empty finite 2D array")
    norms = np.linalg.norm(values, axis=1)
    if np.any(norms == 0) or not np.allclose(norms, 1.0, atol=1e-5):
        raise ValueError("all embeddings must be L2-normalized and nonzero")
    return values @ values.T


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def phash_file(path: str | Path) -> str:
    with Image.open(path) as image:
        return str(imagehash.phash(image.convert("RGB")))


def hamming_hex(first: str, second: str) -> int:
    # int.bit_count is unavailable in the repository's Python 3.9 runtime.
    return bin(int(first, 16) ^ int(second, 16)).count("1")


def exact_duplicate_groups(paths: list[str | Path]) -> list[list[str]]:
    groups: dict[str, list[str]] = {}
    for path in paths:
        groups.setdefault(sha256_file(path), []).append(str(path))
    return [items for items in groups.values() if len(items) > 1]
