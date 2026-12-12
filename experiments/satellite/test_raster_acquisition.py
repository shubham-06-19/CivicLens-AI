import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import reproject
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

from raster_acquisition import align_to_reference, crop_window, projected_bounds


def test_bbox_transforms_to_utm43():
    bounds = projected_bounds([72.895, 19.115, 72.925, 19.140], "EPSG:32643")
    assert bounds[0] < bounds[2] and bounds[1] < bounds[3]
    assert 270000 < bounds[0] < 290000


def test_window_from_bounds():
    transform = from_origin(0, 100, 10, 10)
    window = from_bounds(20, 40, 60, 80, transform)
    assert (window.col_off, window.row_off, window.width, window.height) == (2, 2, 4, 4)


def test_align_to_reference_grid_and_preserve_nodata():
    source = {"array": np.array([[1, 0], [2, 3]], dtype="uint8"), "dtype": np.dtype("uint8"),
              "transform": from_origin(0, 20, 10, 10), "crs": "EPSG:32643", "nodata": 0}
    ref = {"height": 4, "width": 4, "transform": from_origin(0, 20, 5, 5), "crs": "EPSG:32643"}
    out = align_to_reference(source, ref, dst_nodata=0)
    assert out.shape == (4, 4) and out.dtype == np.uint8
    assert 0 in out and set(np.unique(out)).issubset({0, 1, 2, 3})


def test_scl_nearest_resampling_keeps_categories():
    source = np.array([[4, 6], [8, 9]], dtype="uint8")
    destination = np.zeros((4, 4), dtype="uint8")
    reproject(source, destination, src_transform=from_origin(0,20,10,10), src_crs="EPSG:32643",
              dst_transform=from_origin(0,20,5,5), dst_crs="EPSG:32643", resampling=Resampling.nearest)
    assert set(np.unique(destination)) == {4, 6, 8, 9}


def test_missing_or_invalid_raster_inputs(tmp_path):
    missing = tmp_path / "missing.tif"
    with pytest.raises(rasterio.errors.RasterioIOError):
        rasterio.open(missing)
    invalid = tmp_path / "invalid.tif"
    invalid.write_text("not a raster")
    with pytest.raises(rasterio.errors.RasterioIOError):
        rasterio.open(invalid)
