"""Model-download-free checks for visual input and duplicate utilities."""
import hashlib

import numpy as np
import pytest
from PIL import Image, ImageEnhance

from visual_inference import (
    DINOv2CPUEncoder, cosine_similarity_matrix, exact_duplicate_groups,
    hamming_hex, phash_file, sha256_file, validate_embedding, validate_image_input,
)


def test_image_input_validation_accepts_image_rejects_missing_and_corrupt(tmp_path):
    image_path = tmp_path / "valid.png"
    Image.new("RGB", (32, 32), "navy").save(image_path)
    validate_image_input(image_path)
    with pytest.raises(ValueError, match="existing file"):
        validate_image_input(tmp_path / "missing.png")
    corrupt = tmp_path / "corrupt.jpg"
    corrupt.write_bytes(b"not an image")
    with pytest.raises(ValueError, match="readable image"):
        validate_image_input(corrupt)


def test_embedding_dimension_normalization_and_invalid_values():
    vector = np.zeros(384, dtype=np.float32)
    vector[0] = 1
    assert validate_embedding(vector).shape == (384,)
    for bad in (np.ones(383), np.zeros(384), np.full(384, np.nan)):
        with pytest.raises(ValueError):
            validate_embedding(bad)


def test_cosine_similarity_requires_valid_normalized_embeddings():
    values = np.eye(3, dtype=np.float32)
    result = cosine_similarity_matrix(values)
    assert np.allclose(result, np.eye(3))
    with pytest.raises(ValueError):
        cosine_similarity_matrix(np.array([[0.0, 0.0]], dtype=np.float32))
    with pytest.raises(ValueError):
        cosine_similarity_matrix(np.array([[np.inf, 0.0]], dtype=np.float32))


def test_sha256_exact_duplicate_detection(tmp_path):
    first, exact, other = tmp_path / "a.bin", tmp_path / "copy.bin", tmp_path / "b.bin"
    first.write_bytes(b"same bytes")
    exact.write_bytes(first.read_bytes())
    other.write_bytes(b"different")
    assert sha256_file(first) == hashlib.sha256(b"same bytes").hexdigest()
    assert exact_duplicate_groups([first, exact, other]) == [[str(first), str(exact)]]


def test_phash_distance_handles_recompressed_brightness_and_crop(tmp_path):
    source = tmp_path / "source.png"
    base = Image.new("RGB", (128, 96), "white")
    # deterministic high-contrast graphic avoids dependence on downloaded data
    for x in range(15, 110, 12):
        for y in range(12, 84, 12):
            base.paste((x, y, 180), (x, y, x + 7, y + 7))
    base.save(source)
    resized = tmp_path / "resized.jpg"
    base.resize((64, 48)).save(resized, quality=45)
    bright = tmp_path / "bright.jpg"
    ImageEnhance.Brightness(base).enhance(1.1).save(bright)
    crop = tmp_path / "crop.jpg"
    base.crop((12, 8, 116, 88)).save(crop)
    assert len(phash_file(source)) == 16
    assert hamming_hex(phash_file(source), phash_file(resized)) <= 10
    assert hamming_hex(phash_file(source), phash_file(bright)) <= 10
    assert 0 <= hamming_hex(phash_file(source), phash_file(crop)) <= 64


def test_offline_model_loading_passes_local_only_configuration(monkeypatch):
    import visual_inference as module
    calls = []

    class DummyModel:
        def to(self, device):
            calls.append(("device", str(device)))
            return self
        def eval(self):
            calls.append(("eval", True))

    class DummyFactory:
        @staticmethod
        def from_pretrained(model_id, **kwargs):
            calls.append((model_id, kwargs))
            return DummyModel()

    monkeypatch.setattr(module, "AutoImageProcessor", DummyFactory)
    monkeypatch.setattr(module, "AutoModel", DummyFactory)
    DINOv2CPUEncoder(local_files_only=True)
    assert len([call for call in calls if call[0] == module.MODEL_ID]) == 2
    assert all(call[1]["local_files_only"] is True for call in calls if call[0] == module.MODEL_ID)
