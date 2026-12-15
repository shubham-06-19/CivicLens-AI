import json
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import shape

from app.domains.development.analysis import (indices, classify, summarize, analyze,
    STABLE, CHANGED, BUILT_UP, UNKNOWN, OUTSIDE)
from app.domains.development.acquisition import select_pair
from app.domains.development.processor import validate


def fixture():
    inside = np.array([[1, 1, 1], [1, 1, 0]], dtype=bool)
    bands = {"red": np.full(inside.shape, .2), "nir": np.full(inside.shape, .4),
             "swir16": np.full(inside.shape, .2), "scl": np.full(inside.shape, 4)}
    masks = {k: np.ones(inside.shape, dtype=bool) for k in bands}
    return bands, masks, inside


def test_indices_masks_and_zero_denominators():
    bands, masks, inside = fixture()
    bands["scl"][0, 1] = 9
    bands["nir"][0, 2] = bands["red"][0, 2] = 0
    masks["swir16"][1, 0] = False
    bands["red"][1, 1] = np.nan
    n, v, valid = indices(bands, masks, inside)
    assert valid.tolist() == [[True, False, False], [False, False, False]]
    assert n[0, 0] == pytest.approx(-1 / 3)
    assert v[0, 0] == pytest.approx(1 / 3)
    assert np.isnan(n[~valid]).all()


def test_classes_and_conservation():
    inside = np.array([[1, 1, 1, 1, 0]], bool)
    ok = np.array([[1, 1, 1, 0, 0]], bool)
    a = (np.array([[-.2, -.2, -.2, 0, 0]]), np.array([[.6, .6, .6, 0, 0]]), ok)
    b = (np.array([[-.2, .1, .1, 0, 0]]), np.array([[.6, .3, .8, 0, 0]]), ok)
    classes, common, _ = classify(a, b, inside, .1)
    assert classes.tolist() == [[STABLE, BUILT_UP, CHANGED, UNKNOWN, OUTSIDE]]
    summary = summarize(classes, inside, 400)
    assert summary["valid_pixels"] == 3 and common.sum() == 3
    assert sum(summary["areas_m2"].values()) == inside.sum() * 400
    assert summary["common_valid_coverage_percent"] == 75
    with pytest.raises(ValueError):
        classify(a, b, inside, float("nan"))


def test_outputs_and_empty_coverage(tmp_path):
    bands, masks, inside = fixture()
    later = {k: v.copy() for k, v in bands.items()}
    later["swir16"][0, 0] = .6
    later["red"][0, 0] = .5
    profile = {"crs": rasterio.crs.CRS.from_epsg(32643), "transform": from_origin(278560, 2117660, 20, 20),
               "width": 3, "height": 2}
    result = analyze((bands, masks), (later, masks), profile, inside, [{"id": "a"}, {"id": "b"}], tmp_path)
    assert result["pixel_area_m2"] == 400
    assert result["counts"]["built_up_candidate"] == 1
    assert len(result["sensitivity"]) == 4
    with rasterio.open(tmp_path / "change-mask.tif") as ds:
        assert ds.read(1)[1, 2] == OUTSIDE
    features = json.loads((tmp_path / "change.geojson").read_text())["features"]
    assert all(shape(f["geometry"]).is_valid for f in features)
    assert (tmp_path / "baseline-ndbi.png").exists()
    empty = {k: np.zeros_like(v) for k, v in masks.items()}
    with pytest.raises(ValueError, match="No common"):
        analyze((bands, empty), (later, masks), profile, inside, [], tmp_path)


def test_pair_rejects_different_platform_or_orbit():
    def item(id, platform, orbit):
        return {"id": id, "properties": {"platform": platform, "s2:processing_baseline": "05.11",
                "sat:relative_orbit": orbit, "eo:cloud_cover": 1}}
    a = item("S2C_43QBB_20250312_0_L2A", "sentinel-2c", 1)
    b = item("S2C_43QBB_20250322_0_L2A", "sentinel-2c", 2)
    with pytest.raises(ValueError, match="No comparable"):
        select_pair([a], [b])
    b["properties"]["sat:relative_orbit"] = 1
    assert select_pair([a], [b]) == (a, b)


def test_request_validation():
    p = {"baselineDate": "2025-03-12", "eventDate": "2025-03-22",
         "geometry": {"type": "Polygon", "coordinates": [[[72.9, 19.1], [72.91, 19.1],
         [72.91, 19.11], [72.9, 19.1]]]}}
    assert validate(p)[0] == "2025-03-12"
    with pytest.raises(ValueError):
        validate({**p, "eventDate": "2025-03-01"})
    with pytest.raises(ValueError):
        validate({**p, "threshold": float("inf")})


def test_window_rejects_partial_coverage():
    from app.domains.development.acquisition import _window
    from rasterio.io import MemoryFile
    with MemoryFile() as mem:
        with mem.open(driver="GTiff", width=10, height=10, count=1, dtype="uint8",
                      crs="EPSG:4326", transform=from_origin(72.9, 19.2, .01, .01)) as ds:
            assert _window(ds, [72.91, 19.12, 72.98, 19.19]).width > 0
            with pytest.raises(ValueError, match="complete requested AOI"):
                _window(ds, [72.89, 19.12, 72.98, 19.19])
