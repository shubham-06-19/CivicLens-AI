import numpy as np
import pytest
from affine import Affine

from water_detection import calculate_ndwi, pixel_area, reflectance, segment


def test_ndwi_formula_and_zero_denominator():
    result, valid = calculate_ndwi(np.array([[0.3, 0.0]]), np.array([[0.1, 0.0]]), np.array([[True, True]]))
    assert result[0, 0] == pytest.approx(0.5)
    assert valid.tolist() == [[True, False]]


def test_reflectance_scaling_and_offset():
    assert reflectance(np.array([1000], dtype="uint16"), 0.0001, -0.1)[0] == pytest.approx(0.0, abs=1e-7)


def test_threshold_keeps_unknown_distinct():
    out = segment(np.array([[0.2, -0.2, np.nan]]), np.array([[True, True, False]]), 0.0)
    assert out.tolist() == [[1, 0, 255]]


def test_pixel_area_from_affine():
    assert pixel_area(Affine(10, 0, 0, 0, -10, 0)) == 100


def test_empty_valid_observation_rejected():
    values, valid = calculate_ndwi(np.ones((2,2)), np.ones((2,2)), np.zeros((2,2),bool))
    assert valid.sum() == 0
    assert np.isnan(values).all()
