import hashlib
import stat
import pytest
from app.core.artifacts import LocalArtifactStore
from app.core.errors import ProcessorError
from app.core.registry import ProcessorRegistry
from app.geospatial.primitives import RasterMetadata, aligned, pixel_area
from app.vision.primitives import phash_distance, validate_image, sha256
from PIL import Image


def test_registry_rejects_duplicate_and_unknown():
    r=ProcessorRegistry(); fn=lambda *_: None
    r.register("x","y",fn)
    assert r.resolve("x","y") is fn
    with pytest.raises(ValueError): r.register("x","y",fn)
    with pytest.raises(ProcessorError): r.resolve("x","z")


def test_artifact_write_read_and_path_traversal(tmp_path):
    store=LocalArtifactStore(tmp_path)
    ref=store.put("tenant/water/a.bin",b"abc","application/octet-stream","a")
    assert store.read(ref)==b"abc" and ref.sha256==hashlib.sha256(b"abc").hexdigest()
    assert stat.S_IMODE((tmp_path / ref.key).stat().st_mode)==0o640
    with pytest.raises(ProcessorError): store.put("../escape",b"x","text/plain","x")


def test_alignment_area_and_hash_utilities(tmp_path):
    a=RasterMetadata(2,3,"EPSG:32643",(10,0,0,0,-10,0,0,0,1),0,"uint8")
    assert aligned(a,a) and pixel_area(a.transform,a.crs)==100
    image=tmp_path/"i.png"; Image.new("RGB",(12,12),"red").save(image)
    validate_image(image); assert len(sha256(image))==64
    assert phash_distance("0"*16,"0"*16)==0
