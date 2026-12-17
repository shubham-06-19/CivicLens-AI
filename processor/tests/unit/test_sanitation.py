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
    monkeypatch.setattr(provider.provider,"fetch",lambda req, hosts, timeout, **kw: Opener().open(req, timeout))
    geometry={"type":"Polygon","coordinates":[[[72.9,19.1],[72.92,19.1],[72.92,19.14],[72.9,19.14],[72.9,19.1]]]}
    records=provider.fetch(geometry,"2020-01-01","2021-12-31",1)
    assert len(records)==1 and records[0][0]["source_id"]=="123"
    assert seen[0].get_header("Authorization")=="OAuth unit-test-token"
    assert seen[1].get_header("Authorization") is None


@pytest.mark.parametrize("mode", ["UPLOAD", "LIVE"])
def test_suggestions_use_the_stored_image_for_each_source(monkeypatch, mode):
    import hashlib
    import hmac
    from app.domains.sanitation import processor

    data = picture()
    secret = "unit-test-signing-key-with-32-characters"
    monkeypatch.setenv("SANITATION_SUBMISSION_KEY", secret)
    ref = {"key": "sanitation-input/test.jpg", "sha256": hashlib.sha256(data).hexdigest(),
           "artifact_id": "test", "byte_size": len(data), "media_type": "image/png"}
    params = {"runId": "run", "capturedAt": "2024-01-01T00:00:00Z",
              "longitude": 72.9, "latitude": 19.1, "authorizedNoPeople": True,
              "authorizationBasis": "test", "attribution": "test"}
    if mode == "UPLOAD":
        params["imageArtifact"] = ref
    else:
        params.update(geometry={"type": "Polygon", "coordinates": [[[72.9,19.1],[72.91,19.1],
            [72.91,19.11],[72.9,19.11],[72.9,19.1]]]}, startDate="2024-01-01", endDate="2024-01-02", maxImages=1)
    digest = ref["sha256"] if mode == "UPLOAD" else ""
    params["submissionSignature"] = hmac.new(secret.encode(), "\n".join(("job","run",mode,digest)).encode(), hashlib.sha256).hexdigest()
    monkeypatch.setattr(processor, "get_encoder", lambda: None)
    monkeypatch.setattr(processor, "fetch", lambda *args: [({"source_id": "123"}, data)])
    seen = []
    monkeypatch.setattr(processor, "suggest", lambda image, *args: seen.append(image) or {"status":"ABSTAINED","candidates":[]})
    class Store:
        def __init__(self):
            self.written = []
        def read(self, _):
            return data
        def put(self, key, content, *args):
            self.written.append(content)
            return SimpleNamespace(key=key, model_dump=lambda: {"key":key})
    store = Store()
    result = processor.run(SimpleNamespace(parameters=params, job_id="job", execution_id="execution"), store)
    assert len(result["summary"]["observations"]) == 1
    assert seen == ([data] if mode == "UPLOAD" else [store.written[0]])
