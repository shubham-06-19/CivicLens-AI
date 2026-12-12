"""Deterministic regression tests for the EOS-04 flood analysis helpers."""

import json
from pathlib import Path

import numpy as np
import pytest
import rasterio
from affine import Affine
from rasterio.crs import CRS
from shapely.geometry import shape

import flood_detection as flood
from flood_raster_acquisition import NO_DATA, _calibrate_gamma0, _normalize_lia


def test_gamma0_calibration_subtracts_bias_and_preserves_negative_values():
    raw = np.array([[10, 2, 0]], dtype=np.uint16)
    calibrated = _calibrate_gamma0(raw, noise_bias=8, calibration_constant_db=10)
    assert calibrated[0, 0] == pytest.approx(9.2, rel=1e-7)
    assert calibrated[0, 1] == pytest.approx(-0.4, rel=1e-7)
    assert calibrated[0, 2] == NO_DATA


def test_gamma0_calibration_combines_quality_and_nodata_masks():
    raw = np.array([[10, 10, 0]], dtype=np.uint16)
    valid = np.array([[True, False, True]])
    actual = _calibrate_gamma0(raw, 0, 0, valid=valid, source_nodata=0)
    assert actual.tolist() == [[100.0, NO_DATA, NO_DATA]]


def test_log_conversion_is_positive_only():
    gamma = np.array([[1.0, 10.0, 0.0, -1.0, np.nan]])
    valid = np.ones(gamma.shape, dtype=bool)
    db, usable = flood._gamma0_to_db(gamma, valid)
    assert db[0, 0] == pytest.approx(0.0)
    assert db[0, 1] == pytest.approx(10.0)
    assert usable.tolist() == [[True, True, False, False, False]]
    assert np.isnan(db[0, 2:]).all()


def test_nodata_and_lia_sentinel_handling():
    values = np.array([[35.0, -2.0, 40.0, np.nan]], dtype=np.float32)
    mask = np.array([[True, True, False, True]])
    normalized = _normalize_lia(values, mask, source_nodata=-2.0)
    assert normalized.tolist() == [[35.0, NO_DATA, NO_DATA, NO_DATA]]
    db, usable = flood._gamma0_to_db(np.array([[2.0, NO_DATA]]), np.array([[True, True]]))
    assert usable.tolist() == [[True, False]]
    assert np.isnan(db[0, 1])


def test_quality_mask_accepts_only_product_valid_class():
    qa = np.array([[128, 16, 64, 0]], dtype=np.uint16)
    assert flood._quality_valid(qa).tolist() == [[True, False, False, False]]
    with pytest.raises(ValueError, match="unexpected product quality classes"):
        flood._quality_valid(np.array([[128, 7]], dtype=np.uint16))


def _profile(width=2, height=2, crs="EPSG:32646", transform=Affine(18, 0, 0, 0, -18, 36)):
    return {"width": width, "height": height, "crs": CRS.from_user_input(crs), "transform": transform}


def test_raster_alignment_requires_dimensions_crs_and_affine_match():
    flood._validate_aligned_profiles({"hh": _profile(), "hv": _profile()})
    with pytest.raises(ValueError, match="not aligned"):
        flood._validate_aligned_profiles({"hh": _profile(), "event": _profile(width=3)})
    with pytest.raises(ValueError, match="not aligned"):
        flood._validate_aligned_profiles({"hh": _profile(), "event": _profile(crs="EPSG:4326")})
    with pytest.raises(ValueError, match="not aligned"):
        flood._validate_aligned_profiles({"hh": _profile(), "event": _profile(transform=Affine(18, 0, 1, 0, -18, 36))})


def test_common_valid_observation_is_intersection_and_rejects_grid_shape_mismatch():
    first = np.array([[True, True], [False, True]])
    second = np.array([[True, False], [True, True]])
    assert flood._common_valid_mask(first, second).tolist() == [[True, False], [False, True]]
    with pytest.raises(ValueError, match="identical dimensions"):
        flood._common_valid_mask(first, np.ones((1, 2), dtype=bool))


def test_local_incidence_compatibility_excludes_sentinel_and_over_tolerance():
    base = np.array([[30.0, 30.0, NO_DATA]])
    event = np.array([[31.5, 33.0, 30.0]])
    common = np.ones(base.shape, dtype=bool)
    assert flood._incidence_compatible_mask(base, event, common, 2.0).tolist() == [[True, False, False]]


def test_validity_aware_median_ignores_invalid_neighbors_and_centers():
    values = np.array([[0, 0, 0], [0, 100, 0], [0, 0, 1000]], dtype=np.float32)
    valid = np.ones(values.shape, dtype=bool)
    valid[2, 2] = False
    result = flood._masked_median3(values, valid)
    assert result[1, 1] == 0
    assert np.isnan(result[2, 2])
    assert np.isfinite(result[0, 0])


def test_otsu_separates_two_modes_and_rejects_degenerate_samples():
    result = flood._otsu(np.array([-10.0] * 20 + [2.0] * 20), bins=64)
    assert -10.0 < result["threshold_db"] < 2.0
    assert result["valid_sample_count"] == 40
    with pytest.raises(ValueError, match="two distinct finite values"):
        flood._otsu(np.ones(8))
    with pytest.raises(ValueError, match="two distinct finite values"):
        flood._otsu(np.array([]))


def test_hh_hv_candidate_and_transition_classes_include_unresolved_states():
    base_low = np.array([[False, True, False, True, False, True, False, False]])
    event_low = np.array([[False, True, True, False, True, False, False, False]])
    delta = np.array([[0.0, 0.0, -3.0, 3.0, -1.0, 1.0, 0.0, 0.0]])
    valid = np.array([[True, True, True, True, True, True, False, True]])
    inside = np.array([[True, True, True, True, True, True, True, False]])
    classes, stats = flood._water_states(base_low, event_low, delta, 2.0, valid, inside)
    assert classes.tolist() == [[1, 2, 3, 4, 5, 6, 0, 7]]
    assert stats["potential_new_inundation_pixels"] == 1
    assert stats["potential_water_loss_pixels"] == 1
    assert stats["unresolved_nonwater_to_water_transition_pixels"] == 1
    assert stats["unresolved_water_to_nonwater_transition_pixels"] == 1
    assert stats["unknown_pixels"] == 1


def test_persistent_candidate_classification():
    low = np.array([[True, True, False]])
    valid = np.ones(low.shape, dtype=bool)
    classes, stats = flood._water_states(low, low, np.zeros(low.shape), 1.0, valid)
    assert classes.tolist() == [[2, 2, 1]]
    assert stats["persistent_water_candidate_pixels"] == 2


def test_outside_aoi_is_separate_and_unknown_is_not_nonwater():
    low = np.zeros((1, 3), dtype=bool)
    valid = np.array([[True, False, True]])
    inside = np.array([[True, True, False]])
    classes, stats = flood._water_states(low, low, np.zeros((1, 3)), 1.0, valid, inside)
    assert classes.tolist() == [[1, 0, 7]]
    assert stats["unknown_pixels"] == 1


def test_projected_pixel_area_uses_affine_determinant():
    assert flood._pixel_area(Affine(18, 0, 0, 0, -18, 0)) == 324.0
    assert flood._pixel_area(Affine(10, 2, 0, 3, -10, 0)) == 106.0
    with pytest.raises(ValueError, match="zero or invalid"):
        flood._pixel_area(Affine(0, 0, 0, 0, 0, 0))


def test_area_and_classification_conservation_including_unresolved_transitions():
    base = np.array([[False, True, False, True, False, True, False]])
    event = np.array([[False, True, True, False, True, False, False]])
    delta = np.array([[0.0, 0.0, -1.0, 1.0, -3.0, 3.0, 0.0]])
    valid = np.ones(base.shape, dtype=bool)
    classes, stats = flood._water_states(base, event, delta, 2.0, valid)
    areas = flood._area_summary(classes, stats, classes.size, 324.0, valid, np.ones(valid.shape, bool))
    state = areas["state_conservation"]
    assert state["passed"] is True
    assert state["area_identity_passed"] is True
    assert state["event_minus_baseline_water_candidate_pixels"] == 0
    assert state["expansion_minus_depletion_candidate_pixels"] == 0
    assert sum(areas["class_counts"].values()) == classes.size
    assert areas["potential_new_inundation_area"]["area_m2"] == stats["potential_new_inundation_pixels"] * 324.0


def test_empty_valid_observation_is_all_unknown_and_area_reconciles():
    empty = np.zeros((2, 2), dtype=bool)
    classes, stats = flood._water_states(empty, empty, np.zeros((2, 2)), 1.0, empty)
    assert classes.tolist() == [[0, 0], [0, 0]]
    assert stats["unknown_pixels"] == 4
    areas = flood._area_summary(classes, stats, 4, 324.0, empty, np.ones((2, 2), bool))
    assert areas["valid_analysis_area"]["pixels"] == 0
    assert areas["unknown_observation_area"]["pixels"] == 4


def test_threshold_sensitivity_recomputes_candidates_for_offsets():
    base = {"hh": np.array([[0.2]]), "hv": np.array([[0.2]])}
    event = {"hh": np.array([[-0.2]]), "hv": np.array([[-0.2]])}
    thresholds = {"hh": {"threshold_db": 0.0}, "hv": {"threshold_db": 0.0}}
    cases = [flood._sensitivity_case(np.ones((1, 1), bool), np.ones((1, 1), bool),
             base, event, thresholds, event["hh"] - base["hh"], offset, 95.0, 0.3, 324.0,
             np.ones((1, 1), bool)) for offset in (-1.0, 0.0, 1.0)]
    hh_only = [case["strategies"]["hh_only"] for case in cases]
    assert [case["event_water_candidate_pixels"] for case in hh_only] == [0, 1, 1]
    assert [case["baseline_water_candidate_pixels"] for case in hh_only] == [0, 0, 1]
    assert hh_only[1]["potential_new_inundation_area_m2"] == 324.0


def test_dual_polarization_candidate_requires_both_hh_and_hv_below_threshold():
    base = {"hh": np.array([[0.5]]), "hv": np.array([[0.5]])}
    event = {"hh": np.array([[-1.0]]), "hv": np.array([[1.0]])}
    thresholds = {"hh": {"threshold_db": 0.0}, "hv": {"threshold_db": 0.0}}
    result = flood._sensitivity_case(np.ones((1, 1), bool), np.ones((1, 1), bool),
             base, event, thresholds, event["hh"] - base["hh"], 0.0, 95.0, 0.1, 324.0,
             np.ones((1, 1), bool))
    assert result["strategies"]["hh_only"]["event_water_candidate_pixels"] == 1
    assert result["strategies"]["hh_hv_supported"]["event_water_candidate_pixels"] == 0


def test_diagonal_inundation_pixels_export_as_valid_separate_geojson_features(tmp_path):
    classification = np.array([[3, 0], [0, 3]], dtype=np.uint8)
    output = tmp_path / "diagonal.geojson"
    count = flood._write_geojson(output, classification, Affine(10, 0, 500000, 0, -10, 3000000),
                                 CRS.from_epsg(32646))
    payload = json.loads(output.read_text())
    geometries = [shape(feature["geometry"]) for feature in payload["features"]]
    assert count == 2
    assert len(geometries) == 2
    assert all(geometry.is_valid and not geometry.is_empty for geometry in geometries)
