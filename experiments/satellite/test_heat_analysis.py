import numpy as np
import pytest

from heat_analysis import classify_hotspots, kelvin_to_celsius, land_valid, ndvi, qa_valid


def test_kelvin_to_celsius_does_not_reapply_product_scale():
    result = kelvin_to_celsius(np.array([300.0, 310.0], dtype=np.float32))
    np.testing.assert_allclose(result, [26.85, 36.85], atol=2e-5)


def test_quality_mask_excludes_fill_cloud_shadow_snow_and_read_nodata():
    qa = np.array([0, 1 << 3, 1 << 4, 1 << 5, 0], dtype=np.uint16)
    read_mask = np.array([True, True, True, True, False])
    assert qa_valid(qa, read_mask).tolist() == [True, False, False, False, False]


def test_water_flag_is_excluded_from_land_hotspot_population():
    qa = np.array([0, 1 << 7, 0], dtype=np.uint16)
    assert land_valid(qa, np.array([True, True, False])).tolist() == [True, False, False]


def test_ndvi_uses_reflectance_scale_and_offset():
    value, valid = ndvi(np.array([6000]), np.array([10000]), np.array([True]))
    assert valid.tolist() == [True]
    # DN 6000/10000 become 0.5/0.9 reflectance with scale 1e-4 and offset -0.1.
    assert value[0] == pytest.approx(2 / 7, abs=1e-6)


def test_ndvi_zero_denominator_and_invalid_input_remain_unknown():
    value, valid = ndvi(np.array([1, 3]), np.array([-1, 5]), np.array([True, False]),
                        scale=1, offset=0)
    assert valid.tolist() == [False, False]
    assert np.isnan(value).all()


def test_hotspot_and_hot_low_vegetation_classification():
    temp = np.array([[20, 21], [22, 40]], dtype=np.float32)
    vegetation = np.array([[0.8, 0.1], [0.2, 0.05]], dtype=np.float32)
    result = classify_hotspots(temp, np.ones(temp.shape, dtype=bool), vegetation,
                               temp_percentile=75, ndvi_percentile=25)
    assert result["temperature_threshold_c"] == pytest.approx(26.5)
    assert result["hot_mask"].tolist() == [[False, False], [False, True]]
    assert result["hot_low_vegetation_mask"].tolist() == [[False, False], [False, True]]


def test_empty_valid_observations_fail_clearly():
    with pytest.raises(ValueError, match="no valid temperature"):
        classify_hotspots(np.ones((2, 2)), np.zeros((2, 2), dtype=bool))


def test_no_common_valid_vegetation_observations_fail_clearly():
    with pytest.raises(ValueError, match="no common valid vegetation"):
        classify_hotspots(np.ones((2, 2)), np.ones((2, 2), dtype=bool),
                          np.full((2, 2), np.nan))
