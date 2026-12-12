import pytest
from datetime import datetime, timezone
from pystac import Asset, Item

from catalog_search import extract_item, search_catalog, validate_bbox, validate_dates


def test_bbox_validation():
    assert validate_bbox([1, 2, 3, 4]) == [1, 2, 3, 4]
    with pytest.raises(ValueError): validate_bbox([1, 2, 3])
    with pytest.raises(ValueError): validate_bbox([3, 2, 1, 4])


def test_dates_validation():
    assert validate_dates("2025-01-01", "2025-03-31").startswith("2025-01-01T00:00:00Z/")
    with pytest.raises(ValueError): validate_dates("2025-03-31", "2025-01-01")
    with pytest.raises(ValueError): validate_dates("bad", "2025-01-01")


def test_metadata_extraction_and_missing_assets():
    item = Item("scene-1", {"type": "Polygon", "coordinates": [[[72, 19], [73, 19], [73, 20], [72, 20], [72, 19]]]},
                [72, 19, 73, 20], datetime(2025, 2, 1, tzinfo=timezone.utc),
                {"eo:cloud_cover": 10})
    item.add_asset("B03", Asset(href="https://example.test/b03.tif"))
    item.add_asset("B08", Asset(href="https://example.test/b08.tif"))
    extracted = extract_item(item, "https://catalog.test/v1", "sentinel-2-l2a")
    assert extracted["scene_id"] == "scene-1"
    assert extracted["green_asset"] == "B03" and extracted["nir_asset"] == "B08"
    assert extracted["scene_classification_asset"] is None
    assert extracted["cloud_cover_percent"] == 10


def test_empty_results_and_connection_failure(monkeypatch):
    class EmptySearch:
        def items(self): return iter(())
    class EmptyClient:
        def search(self, **kwargs): return EmptySearch()
    monkeypatch.setattr("catalog_search.Client.open", lambda *a, **k: EmptyClient())
    assert search_catalog("https://catalog.test", "c", [1, 2, 3, 4], "2025-01-01", "2025-01-02", 20, 5)["scenes"] == []
    def fail(*a, **k): raise TimeoutError("catalogue timeout")
    monkeypatch.setattr("catalog_search.Client.open", fail)
    with pytest.raises(TimeoutError): search_catalog("https://catalog.test", "c", [1, 2, 3, 4], "2025-01-01", "2025-01-02", 20, 5)
