"""Regression tests for the environment smoke-test helpers."""

from pathlib import Path

from environment_check import _geotiff_check


def test_temporary_geotiff_round_trip_and_cleanup():
    detail = _geotiff_check()
    assert "4x4" in detail
    assert "removed" in detail


def test_temporary_directory_cleanup_is_checked_after_context_exit():
    detail = _geotiff_check()
    assert detail == "4x4, EPSG:32643, values and transform verified; temporary directory removed"
