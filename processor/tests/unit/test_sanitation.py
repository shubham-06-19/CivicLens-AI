import io
from types import SimpleNamespace
import numpy as np
import pytest
from PIL import Image
from app.core.errors import ProcessorError
from app.domains.sanitation.vision import analyze, inspect_image
from app.domains.sanitation.acquisition import allowed, read_limited
from app.domains.sanitation.processor import run


def picture():
    data=io.BytesIO()
    Image.new("RGB",(64,64),(90,120,100)).save(data,format="PNG")
    return data.getvalue()


def test_review_only_and_hashes():
    result=analyze(picture())
    assert result["detection_status"]=="HUMAN_REVIEW_REQUIRED"
    assert len(result["sha256"])==64 and len(result["phash"])==16
    assert result["model"]["status"]=="UNAVAILABLE" and result["quality"]["status"]=="REVIEW"


def test_rejects_corruption_and_bad_embeddings():
    for data in (b"",b"not an image"):
        with pytest.raises(ValueError): inspect_image(data)
    class BadEncoder:
        def embed(self,image): return np.zeros(384)
    with pytest.raises(ValueError): analyze(picture(),BadEncoder())


def test_provider_host_and_size_bounds():
    assert allowed("https://scontent.fbcdn.net/a")
    assert not allowed("https://fbcdn.net.attacker.example/a")
    assert not allowed("http://mapillary.com/a")
    with pytest.raises(ValueError): read_limited(io.BytesIO(b"1234"),3)


def test_unsigned_jobs_rejected(monkeypatch):
    monkeypatch.setenv("SANITATION_SUBMISSION_KEY","x"*32)
    request=SimpleNamespace(job_id="job",parameters={"runId":"run","submissionSignature":"bad"})
    with pytest.raises(ProcessorError) as exc: run(request,None)
    assert exc.value.code=="SANITATION_AUTHORIZATION_REQUIRED"


def test_mapillary_bounded_search_keeps_token_off_image_requests(monkeypatch):
    import json
    import app.domains.sanitation.acquisition as provider
    monkeypatch.setenv("MAPILLARY_ACCESS_TOKEN","unit-test-token")
    seen=[]
    class Opener:
        def open(self,request,timeout):
            seen.append(request)
            if request.full_url.startswith("https://graph.mapillary.com/"):
                rows=[{"id":"123","captured_at":1609459200000,"computed_geometry":{"coordinates":[72.91,19.12]},
                       "thumb_1024_url":"https://images.fbcdn.net/test","creator":{"username":"test"}}]
                return io.BytesIO(json.dumps({"data":rows}).encode())
            return io.BytesIO(picture())
    monkeypatch.setattr(provider,"build_opener",lambda *args:Opener())
    geometry={"type":"Polygon","coordinates":[[[72.9,19.1],[72.92,19.1],[72.92,19.14],[72.9,19.14],[72.9,19.1]]]}
    records=provider.fetch(geometry,"2020-01-01","2021-12-31",1)
    assert len(records)==1 and records[0][0]["source_id"]=="123"
    assert seen[0].get_header("Authorization")=="OAuth unit-test-token"
    assert seen[1].get_header("Authorization") is None
