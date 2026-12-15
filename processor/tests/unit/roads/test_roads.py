import hashlib
import io
import json
from pathlib import Path

import pytest
from PIL import Image
from shapely.geometry import mapping, box

from app.core.errors import ProcessorError
from app.domains.roads.acquisition import _cdn_url, read_cache, fetch_mapillary
from app.domains.roads.analysis import analyze, comparison_candidates, image_quality
from app.domains.roads.processor import validate, run

GEOMETRY = mapping(box(72.89, 19.11, 72.93, 19.14))


def picture(color=(100, 110, 120)):
    output=io.BytesIO()
    Image.new("RGB", (200, 160), color).save(output, format="JPEG")
    return output.getvalue()


def cache(tmp_path):
    (tmp_path / "images").mkdir()
    data=picture()
    images=[]
    for identifier, lon in [("123", 72.9), ("456", 72.91)]:
        (tmp_path / "images" / (identifier+".jpg")).write_bytes(data)
        images.append({"image_id":identifier,"longitude":lon,"latitude":19.12,
                       "captured_at":"2022-05-15T00:00:00Z","sha256":hashlib.sha256(data).hexdigest(),
                       "attribution":"Contributor, Mapillary, CC BY-SA 4.0"})
    (tmp_path / "acquisition-manifest.json").write_text(json.dumps({"provider":"Mapillary","images":images}))
    return tmp_path


def test_cache_filters_aoi_dates_and_verifies_hash(tmp_path):
    root=cache(tmp_path)
    records=read_cache(root,GEOMETRY,"2020-01-01","2023-01-01",1)
    assert len(records)==1 and records[0][0]["image_id"]=="123"
    assert not read_cache(root,GEOMETRY,"2010-01-01","2011-01-01",20)
    (root / "images/123.jpg").write_bytes(picture((20,20,20)))
    with pytest.raises(ProcessorError): read_cache(root,GEOMETRY,"2020-01-01","2023-01-01",20)


def test_quality_duplicates_and_unknown_detection(tmp_path):
    records=read_cache(cache(tmp_path),GEOMETRY,"2020-01-01","2023-01-01",20)
    result=analyze(records)
    assert result["summary"]["exact_duplicate_pairs"]==[["123","456"]]
    assert result["summary"]["near_duplicate_candidates"]==[]
    assert result["observations"][0]["detection_status"]=="UNAVAILABLE"
    assert image_quality(picture((0,0,0)))["status"]=="LOW_QUALITY"


def test_historical_pairs_require_heading_location_and_time():
    a={"image_id":"1","longitude":72.9,"latitude":19.12,"captured_at":"2020-01-01T00:00:00Z","heading_degrees":359}
    b={**a,"image_id":"2","captured_at":"2021-01-01T00:00:00Z","heading_degrees":1}
    assert len(comparison_candidates([a,b]))==1
    assert not comparison_candidates([a,{**b,"heading_degrees":None}])
    assert not comparison_candidates([a,{**b,"longitude":73.0}])
    assert not comparison_candidates([a,{**b,"heading_degrees":90}])


def test_request_validation_and_provider_url_constraints():
    params={"geometry":GEOMETRY,"startDate":"2020-01-01","endDate":"2023-01-01","maxImages":20,"sourceMode":"CACHE"}
    assert validate(params)[3:]==(20,"CACHE")
    for update in [{"maxImages":26},{"maxImages":True},{"sourceMode":"UPLOAD"},{"endDate":"2019-01-01"},
                   {"geometry":{"type":"Point","coordinates":[72.9,19.12]}}]:
        with pytest.raises(ProcessorError): validate({**params,**update})
    assert _cdn_url("https://scontent.xx.fbcdn.net/image.jpg")
    assert not _cdn_url("https://fbcdn.net.example.org/image.jpg")
    assert not _cdn_url("http://fbcdn.net/image.jpg")


def test_live_without_credentials_fails_safely(monkeypatch):
    monkeypatch.delenv("MAPILLARY_ACCESS_TOKEN",raising=False)
    with pytest.raises(ProcessorError) as error:
        fetch_mapillary(GEOMETRY,"2020-01-01","2023-01-01",20)
    assert error.value.code=="ROADS_PROVIDER_NOT_CONFIGURED"


def test_run_stores_images_and_summary(tmp_path,monkeypatch):
    from app.domains.roads import processor
    monkeypatch.setattr(processor, "get_encoder", lambda: None)
    root=cache(tmp_path)
    monkeypatch.setenv("ROADS_INPUT_ROOT",str(root))
    class Ref:
        def __init__(self,key,data): self.key,self.data=key,data
        def model_dump(self): return {"key":self.key,"sha256":hashlib.sha256(self.data).hexdigest()}
    class Store:
        def __init__(self): self.files={}
        def put(self,key,data,media,identifier):
            self.files[key]=data
            return Ref(key,data)
    store=Store()
    result=run({"geometry":GEOMETRY,"startDate":"2020-01-01","endDate":"2023-01-01"},"job","execution",store)
    assert len(result["output_artifacts"])==3
    assert result["summary"]["observations"][0]["image_artifact_key"] in store.files
    assert json.loads(store.files["job/roads/execution/analysis.json"])["domain"]=="roads"


def test_run_uses_normalized_embeddings_for_similarity(tmp_path, monkeypatch):
    import numpy as np
    from app.domains.roads import processor

    class Encoder:
        def embed(self, image):
            vector = np.zeros(384, dtype=np.float32)
            vector[0] = 1
            return vector

    class Ref:
        def model_dump(self):
            return {}

    class Store:
        def put(self, *args):
            return Ref()

    monkeypatch.setenv("ROADS_INPUT_ROOT", str(cache(tmp_path)))
    monkeypatch.setattr(processor, "get_encoder", lambda: Encoder())
    result = run({"geometry": GEOMETRY, "startDate": "2020-01-01", "endDate": "2023-01-01"},
                 "job", "execution", Store())
    assert result["summary"]["visual_similarity"]["status"] == "VERIFIED"
    assert result["summary"]["visual_similarity"]["pairs"][0]["cosine_similarity"] == 1
