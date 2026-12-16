import pytest

from app.vision.inference_guard import inference_slot


def test_slot_is_optional_and_serializes_shared_inference(tmp_path, monkeypatch):
    monkeypatch.delenv("CIVICLENS_INFERENCE_LOCK", raising=False)
    with inference_slot():
        pass
    monkeypatch.setenv("CIVICLENS_INFERENCE_LOCK", str(tmp_path / "inference.lock"))
    with inference_slot():
        with pytest.raises(TimeoutError):
            with inference_slot(timeout=0):
                pytest.fail("Concurrent inference must not start")
    with inference_slot(timeout=0):
        pass
