import io

import pytest
from PIL import Image

from app.vision.civic_candidates import PROMPTS, suggest


def image_bytes():
    out = io.BytesIO()
    Image.new("RGB", (160, 120), "white").save(out, "PNG")
    return out.getvalue()


class StubDetector:
    def detect(self, image, domain, threshold):
        assert image.size == (160, 120)
        assert domain == "roads"
        assert threshold == 0.2
        return [{"label": PROMPTS[domain][0], "type": "POTHOLE", "score": 0.3, "box": {"x": 0.1, "y": 0.2, "width": 0.4, "height": 0.4}}]


def test_suggestions_require_review_and_preserve_score_meaning(monkeypatch):
    monkeypatch.delenv("CIVICLENS_OWL_MODEL_DIR", raising=False)
    result = suggest(image_bytes(), "roads", "USABLE_FOR_REVIEW", StubDetector(), 0.2)
    assert result["status"] == "REVIEW_REQUIRED"
    assert result["review_required"] is True
    assert result["score_type"] == "uncalibrated_detection_score"
    assert result["candidates"][0]["score"] == 0.3


def test_abstains_without_model_or_quality(monkeypatch):
    monkeypatch.delenv("CIVICLENS_OWL_MODEL_DIR", raising=False)
    assert suggest(image_bytes(), "roads", "USABLE_FOR_REVIEW")["reason"] == "model_not_configured"
    assert suggest(image_bytes(), "roads", "REVIEW", StubDetector())["reason"] == "image_quality"


def test_invalid_image_and_unavailable_model_abstain():
    class Broken:
        def detect(self, *args):
            raise RuntimeError("offline model unavailable")

    assert suggest(b"bad", "education", "USABLE_FOR_REVIEW", Broken())["status"] == "ABSTAINED"
    assert suggest(image_bytes(), "education", "USABLE_FOR_REVIEW", Broken())["reason"] == "model_or_image_unavailable"


def test_threshold_and_domain_validation():
    with pytest.raises(ValueError):
        suggest(image_bytes(), "roads", "USABLE_FOR_REVIEW", threshold=1)
    with pytest.raises(ValueError):
        suggest(image_bytes(), "unknown", "USABLE_FOR_REVIEW")


def test_no_candidates_is_not_a_negative_finding():
    class Empty:
        def detect(self, *args):
            return []

    result = suggest(image_bytes(), "sanitation", "USABLE_FOR_REVIEW", Empty())
    assert result["status"] == "ABSTAINED"
    assert result["reason"] == "no_candidates_above_threshold"
    assert result["candidates"] == []



def test_private_submissions_reject_before_candidate_inference(monkeypatch):
    from types import SimpleNamespace
    from app.core.errors import ProcessorError
    from app.domains.nutrition import processor as nutrition
    from app.domains.sanitation import processor as sanitation
    from app.domains.education import processor as education

    def forbidden(*args):
        pytest.fail("Candidate inference ran before authorization")

    for module in (nutrition, sanitation, education):
        monkeypatch.setattr(module, "suggest", forbidden)
    monkeypatch.setenv("SANITATION_SUBMISSION_KEY", "test-key-" * 5)
    for module, params in (
        (nutrition, {"foodOnlyConfirmed": False}),
        (sanitation, {"runId": "test", "submissionSignature": "invalid"}),
        (education, {"facilityOnlyApproved": False}),
    ):
        with pytest.raises(ProcessorError):
            module.run(SimpleNamespace(job_id="test", parameters=params), None)
