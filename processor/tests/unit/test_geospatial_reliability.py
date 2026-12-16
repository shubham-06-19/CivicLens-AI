import numpy as np
import pytest
from rasterio.crs import CRS
from rasterio.transform import from_origin

from app.domains.water.analysis import reflectance, calculate_ndwi
from app.domains.water.processor import candidate_shortlist, choose_observations
from app.domains.flood.reliability import spatial_support
from app.domains.atmosphere.aot import comparison_support, valid_aot_mask
from app.domains.development.analysis import candidate_coherence, BUILT_UP


def test_calibration_cancellation_and_real_negative_are_distinguished():
    values = reflectance(np.array([1000, 999, 2000]), .0001, -.1)
    assert values[0] == 0
    assert values[1] < 0
    ndwi, valid = calculate_ndwi(values, np.full(3, .1), np.ones(3, bool))
    assert valid.tolist() == [True, False, True]
    assert np.isnan(ndwi[1])
    with pytest.raises(ValueError):
        reflectance(np.array([1]), float("nan"), 0)


def test_shortlist_and_actual_common_coverage_selection():
    scenes = [{"properties": {"datetime": f"2025-03-{d:02d}T00:00:00Z", "eo:cloud_cover": 1}}
              for d in range(1, 7)]
    assert len(candidate_shortlist(scenes)) == 4
    profile = {"crs": CRS.from_epsg(32643), "transform": from_origin(0, 20, 10, 10),
               "width": 2, "height": 2}
    def acquired(day, valid):
        return {"scene": {"datetime": f"2025-03-{day:02d}T00:00:00Z"}, "profile": profile,
                "green": np.full((2, 2), 2000), "nir": np.full((2, 2), 2000),
                "green_scale": .0001, "green_offset": -.1, "nir_scale": .0001, "nir_offset": -.1,
                "green_mask": valid, "nir_mask": valid, "scl_mask": valid, "scl": np.full((2, 2), 4)}
    full = np.ones((2, 2), bool)
    poor = np.array([[1, 0], [0, 0]], bool)
    selected, diagnostic = choose_observations([acquired(1, full), acquired(2, full), acquired(3, poor)])
    assert [x["scene"]["datetime"][8:10] for x in selected] == ["01", "02"]
    assert diagnostic["common_valid_area_m2"] == 400


def test_flood_support_keeps_unknown_and_isolated_separate():
    classes = np.array([[3, 3, 1, 0], [3, 3, 1, 3], [7, 1, 5, 2]], dtype=np.uint8)
    mask, stats = spatial_support(classes, minimum_pixels=4)
    assert stats["supported_pixels"] == 4
    assert stats["isolated_candidate_pixels"] == 1
    assert stats["unresolved_transition_pixels"] == 1
    assert mask[0, 3] == mask[2, 0] == 255
    assert mask[1, 3] == 1 and mask[0, 0] == 2


def test_aot_support_abstains_on_sparse_cells_and_rejects_invalid_qa():
    assert comparison_support(3, 650)["status"] == "INSUFFICIENT_COMMON_COVERAGE"
    assert comparison_support(10, 100)["status"] == "DESCRIPTIVE_ONLY"
    assert not comparison_support(10, 100)["trend_validated"]
    valid = valid_aot_mask(np.array([.1, .2]), np.array([1.1, .6]), np.zeros(2), np.zeros(2))
    assert valid.tolist() == [False, True]
    with pytest.raises(ValueError):
        comparison_support(5, 4)


def test_development_spatial_support_is_diagnostic():
    classes = np.array([[BUILT_UP, BUILT_UP, 0, 0], [BUILT_UP, 0, 0, BUILT_UP]], dtype=np.uint8)
    result = candidate_coherence(classes)
    assert result["supported_pixels"] == 3
    assert result["isolated_or_weak_pixels"] == 1


def test_heat_ndvi_uses_each_band_calibration():
    from app.domains.heat.analysis import calculate_ndvi
    result, valid = calculate_ndvi(np.array([1000, 1000]), np.array([1000, 1000]),
                                   np.array([True, False]), .0001, 0, .0002, 0)
    assert valid.tolist() == [True, False]
    assert result[0] == pytest.approx(1 / 3, abs=1e-7)
    assert np.isnan(result[1])
    with pytest.raises(ValueError):
        calculate_ndvi(np.array([1]), np.array([1]), np.array([True]), float("nan"), 0)


def test_shortlist_prefers_aoi_footprint_before_scene_cloud():
    from shapely.geometry import box, mapping
    scenes = [{"properties": {"datetime": "2025-03-12T00:00:00Z", "eo:cloud_cover": 0},
               "geometry": mapping(box(0, 0, .2, 1))},
              {"properties": {"datetime": "2025-03-12T00:00:00Z", "eo:cloud_cover": 10},
               "geometry": mapping(box(0, 0, 1, 1))}]
    assert candidate_shortlist(scenes, bbox=[0, 0, 1, 1]) == [scenes[1]]
