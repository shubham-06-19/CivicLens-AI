import json
import asyncio
from types import SimpleNamespace

import numpy as np
import pytest

from app.core.errors import ProcessorError
from app.domains.atmosphere.aot import AotGranule, aggregate_projected, compare_grids, read_granule, select_wavelength, valid_aot_mask
from app.domains.atmosphere.analysis import hotspot_mask, summarize, write_outputs
from app.domains.atmosphere.processor import _hotspot_geometry_geojson, validate_parameters
from app.domains.atmosphere import processor as atmosphere_processor


def granule(values, qa=None, observed="2025-01-17T06:42:47Z"):
    aot = np.asarray(values, dtype=float)
    rows, cols = aot.shape
    longitude = np.tile(np.linspace(72.5, 73.4, cols), (rows, 1))
    latitude = np.tile(np.linspace(18.6, 19.4, rows)[:, None], (1, cols))
    qa = np.ones_like(aot) if qa is None else np.asarray(qa, dtype=float)
    return AotGranule("scene-test", observed, longitude, latitude, aot, qa,
                      np.full_like(aot, 0.05), 494.0, "1")


def test_selects_nearest_wavelength_without_unit_conversion():
    cube = np.array([[[1.0, 2.0], [3.0, 4.0]]])
    selected = select_wavelength(cube, np.array([380.0, 494.0]), 494)
    np.testing.assert_array_equal(selected, [[2.0, 4.0]])
    with pytest.raises(ValueError):
        select_wavelength(np.ones((2, 3)), np.array([380.0, 494.0]))


def test_netcdf_product_parser_selects_aot_qa_precision_and_geolocation(tmp_path):
    from netCDF4 import Dataset
    path = tmp_path / "small-aot.nc"
    with Dataset(path, "w", format="NETCDF4") as root:
        group = root.createGroup("PRODUCT")
        group.createDimension("time", 1); group.createDimension("scanline", 2)
        group.createDimension("ground_pixel", 2); group.createDimension("wavelength", 2)
        wavelength = group.createVariable("wavelength", "f4", ("wavelength",))
        wavelength.units = "nm"; wavelength[:] = [380, 494]
        dims = ("time", "scanline", "ground_pixel", "wavelength")
        variable = group.createVariable("aerosol_optical_thickness", "f4", dims)
        variable.units = "1"; variable[:] = [[[[.1, .2], [.2, .3]], [[.3, .4], [.4, .5]]]]
        precision = group.createVariable("aerosol_optical_thickness_precision", "f4", dims)
        precision[:] = np.full((1, 2, 2, 2), .05)
        qa = group.createVariable("qa_value", "f4", dims, fill_value=np.nan)
        qa[:] = np.full((1, 2, 2, 2), .8)
        flags = group.createVariable("processing_quality_flags", "u4", dims)
        flags[:] = np.zeros((1, 2, 2, 2), dtype=np.uint32)
        coords = ("time", "scanline", "ground_pixel")
        lon = group.createVariable("longitude", "f4", coords); lon[:] = [[[72.8, 72.9], [72.8, 72.9]]]
        lat = group.createVariable("latitude", "f4", coords); lat[:] = [[[19., 19.], [19.1, 19.1]]]
    result = read_granule(path, "fixture-scene", "2025-01-01T00:00:00Z")
    assert result.wavelength_nm == 494
    assert result.units == "1"
    np.testing.assert_allclose(result.aot, [[.2, .3], [.4, .5]], rtol=0, atol=1e-7)
    np.testing.assert_allclose(result.qa, .8, rtol=0, atol=1e-7)
    assert np.all(result.processing_flags == 0)
    assert result.longitude.shape == result.aot.shape


def test_quality_mask_rejects_low_qa_and_missing_pixels():
    values = np.array([[0.1, 0.2, np.nan]])
    qa = np.array([[0.5, 0.5001, 0.9]])
    valid = valid_aot_mask(values, qa, np.array([[72.8, 72.8, 72.8]]),
                           np.array([[19.0, 19.0, 19.0]]), 0.5)
    np.testing.assert_array_equal(valid, [[False, True, False]])


def test_documented_processing_flags_are_conservative_fallback_for_absent_qa():
    valid = valid_aot_mask(np.array([[.2, .3, .4]]), np.full((1, 3), np.nan),
                           np.full((1, 3), 72.8), np.full((1, 3), 19.0),
                           processing_flags=np.array([[0, 65, 32768]], dtype=np.uint32))
    np.testing.assert_array_equal(valid, [[True, False, False]])


def test_invalid_geolocation_and_empty_valid_coverage_are_preserved():
    valid = valid_aot_mask(np.array([[.2, .3]]), np.ones((1, 2)),
                           np.array([[72.8, np.nan]]), np.array([[19., 19.]]))
    np.testing.assert_array_equal(valid, [[True, False]])
    summary = summarize(granule([[np.nan, np.nan]]))
    assert summary["statistics"]["valid_grid_cells"] == 0
    assert summary["statistics"]["mean"] is None
    assert not summary["valid_grid"].any()


def test_projected_aggregation_uses_source_pixel_centres_and_leaves_empty_cells_unknown():
    result = aggregate_projected(np.array([[72.8, 72.8]]), np.array([[19.0, 19.0]]),
                                 np.array([[.2, .4]]), np.array([[True, True]]),
                                 (72.7, 18.9, 72.9, 19.1), 5000)
    assert result["valid_source_pixels"] == 2
    assert np.isfinite(result["values"]).sum() == 1
    assert np.isclose(result["values"][np.isfinite(result["values"])][0], .3)


def test_historical_comparison_uses_common_finite_cells():
    result = compare_grids(np.array([[.1, np.nan], [.3, .4]]),
                           np.array([[.2, .8], [.3, .1]]))
    assert result["comparable_cells"] == 3
    assert np.isnan(result["change"][0, 1])
    assert result["change_mean"] == pytest.approx(-1 / 15)


def test_relative_hotspot_and_shape_checks():
    hot, threshold = hotspot_mask(np.array([[1., 2.], [3., 4.]]), np.ones((2, 2), bool))
    assert threshold == pytest.approx(3.25)
    np.testing.assert_array_equal(hot, [[False, False], [False, True]])
    with pytest.raises(ValueError):
        hotspot_mask(np.ones((2, 2)), np.ones((1, 2), bool))
    empty, no_threshold = hotspot_mask(np.full((2, 2), np.nan), np.zeros((2, 2), bool))
    assert not empty.any() and no_threshold is None


def test_aot_product_generates_raster_geojson_summary_and_preview(tmp_path):
    source = granule([[.1, .2], [.3, .7]])
    result = summarize(source, (72.35, 18.45, 73.55, 19.55))
    output = write_outputs(source, result, tmp_path)
    assert all(__import__("pathlib").Path(item).is_file() for item in output["files"])
    import rasterio
    with rasterio.open(tmp_path / "aot-494nm.tif") as ds:
        assert ds.crs.to_string() == "EPSG:32643"
        assert ds.nodata == -9999
    collection = json.loads((tmp_path / "relative-aerosol-hotspots.geojson").read_text())
    assert collection["type"] == "FeatureCollection"
    assert all(f["geometry"]["coordinates"] for f in collection["features"])
    summary = json.loads((tmp_path / "analysis.json").read_text())
    assert summary["measurement"] == "aerosol optical thickness"
    assert "AQI" in " ".join(summary["scientific_limitations"])
    assert summary["relative_hotspot"]["status"] == "exploratory"


def test_finding_geometry_unions_only_generated_wgs84_hotspot_features(tmp_path):
    path = tmp_path / "hotspots.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {}, "geometry": {
            "type": "Polygon", "coordinates": [[[72.8, 19.0], [72.81, 19.0],
                [72.81, 19.01], [72.8, 19.01], [72.8, 19.0]]]}},
        {"type": "Feature", "properties": {}, "geometry": {
            "type": "Polygon", "coordinates": [[[72.82, 19.0], [72.83, 19.0],
                [72.83, 19.01], [72.82, 19.01], [72.82, 19.0]]]}}
    ]}))
    geometry = json.loads(_hotspot_geometry_geojson(path))
    assert geometry["type"] == "MultiPolygon"
    assert len(geometry["coordinates"]) == 2
    path.write_text(json.dumps({"type": "FeatureCollection", "features": []}))
    assert _hotspot_geometry_geojson(path) is None


def test_only_verified_product_and_bounded_dates_are_accepted():
    bounds, observed, comparison, geometry = validate_parameters({
        "product": "AEROSOL_OPTICAL_THICKNESS", "observationDate": "2025-01-17",
        "comparisonDate": "2025-01-01", "bbox": [72.35, 18.45, 73.55, 19.55]})
    assert bounds[0] == pytest.approx(72.35)
    assert observed.isoformat() == "2025-01-17"
    assert comparison.isoformat() == "2025-01-01"
    assert geometry is None
    with pytest.raises(ProcessorError):
        validate_parameters({"product": "NO2", "observationDate": "2025-01-17"})
    with pytest.raises(ProcessorError):
        validate_parameters({"product": "AEROSOL_OPTICAL_THICKNESS", "observationDate": "2025-01-17",
                             "calculateAqi": True})
    with pytest.raises(ProcessorError):
        validate_parameters({"product": "AEROSOL_OPTICAL_THICKNESS", "observationDate": "bad"})
    with pytest.raises(ProcessorError):
        validate_parameters({"product": "AEROSOL_OPTICAL_THICKNESS", "observationDate": "2025-02-31"})


def test_processor_reads_hotspot_geometry_before_temporary_outputs_are_removed(monkeypatch):
    source = granule([[.1, .2], [.3, .7]])
    monkeypatch.setattr(atmosphere_processor, "_search", lambda *_: {"id": "scene-test", "observed_at": source.observed_at, "orbit": 1})
    monkeypatch.setattr(atmosphere_processor, "_download", lambda *_: (10, "a" * 64))
    monkeypatch.setattr(atmosphere_processor, "read_granule", lambda *_: source)
    class Store:
        def put(self, key, data, media, artifact_id):
            return SimpleNamespace(model_dump=lambda: {"key": key, "artifact_id": artifact_id,
                "sha256": "b" * 64, "media_type": media})
    request = SimpleNamespace(parameters={"product": "AEROSOL_OPTICAL_THICKNESS", "observationDate": "2025-01-17",
        "bbox": [72.35, 18.45, 73.55, 19.55]}, job_id="job", execution_id="execution")
    result = asyncio.run(atmosphere_processor.process_atmosphere(request, SimpleNamespace(check_cancelled=lambda: None), Store()))
    assert result["finding"]["geometryGeoJson"] is not None
    assert result["output_artifacts"]
    json.dumps(result, allow_nan=False)  # The HTTP result must not contain a circular reference.
