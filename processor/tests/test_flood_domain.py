import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.registry import ProcessorRegistry
from app.domains.flood.analysis_runner import BASELINE_ID, EVENT_ID, compact_result, validate_selection
from app.domains.flood.processor import register
from app.domains.flood import processor as flood_processor
from app.domains.flood.bhoonidhi import acquire_approved_baseline


def test_supported_real_scene_pair_and_baseline_controls():
    value = validate_selection({"baselineSceneId": BASELINE_ID, "eventSceneId": EVENT_ID,
                                "incidenceToleranceDeg": 2, "speckleFilter": "median3-db"})
    assert value["baselineSceneId"] == BASELINE_ID
    assert value["eventSceneId"] == EVENT_ID
    assert value["incidenceToleranceDeg"] == 2.0


@pytest.mark.parametrize("parameters", [
    {"baselineSceneId": "unverified-scene"},
    {"eventSceneId": "unverified-scene"},
    {"incidenceToleranceDeg": 4},
    {"incidenceToleranceDeg": True},
    {"speckleFilter": "invalid"},
    {"waterThresholdOffsetDb": 2},
    {"changePercentile": 50},
])
def test_rejects_unvalidated_selection_or_controls(parameters):
    with pytest.raises(ValueError):
        validate_selection(parameters)


def test_compact_result_preserves_exploratory_status_and_counts():
    metadata = {
        "source_scenes": {"baseline": {"datetime": "2024-05-22"}, "event": {"datetime": "2024-06-25"}},
        "input_validation": {"grid": {"width": 729, "height": 935},
                             "common_valid_observation_coverage_percent_of_aoi_pixels": 96.4}, "pixel_area_m2": 324,
        "classification": {"counts": {"potential_new_inundation_pixels": 6522},
                           "areas": {"valid_analysis_area": {"pixels": 635739},
                                     "unknown_observation_area": {"pixels": 23747},
                                     "potential_new_inundation_area": {"area_m2": 2113128},
                                     "potential_water_loss_area": {"area_m2": 300672},
                                     "unresolved_transition_area": {"area_m2": 2441988}}},
        "water_thresholds": {"hh": {"threshold_db": -13.5}}, "limitations": ["Exploratory only"]}
    result = compact_result(metadata)
    assert result["status"] == "EXPLORATORY_ONLY"
    assert result["counts"]["potential_new_inundation_pixels"] == 6522
    assert result["potentialNewInundationArea"]["area_m2"] == 2113128
    assert result["validCoveragePercent"] == 96.4


def test_registry_registers_flood_analysis_operation():
    registry = ProcessorRegistry()
    register(registry, SimpleNamespace())
    assert callable(registry.resolve("flood", "analysis"))


def test_provider_refresh_stops_before_network_without_environment_credentials(monkeypatch, tmp_path):
    (tmp_path / "bhoonidhi_client.py").touch()
    monkeypatch.setenv("FLOOD_EXPERIMENTS_DIR", str(tmp_path))
    monkeypatch.delenv("BHOONIDHI_USERNAME", raising=False)
    monkeypatch.delenv("BHOONIDHI_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match="BHOONIDHI_USERNAME and BHOONIDHI_PASSWORD"):
        acquire_approved_baseline()


def test_processor_publishes_generated_outputs_as_artifact_references(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    generated = work / "potential-inundation.geojson"
    generated.write_text('{"type":"FeatureCollection","features":[]}')
    metadata = {"generated": True}
    monkeypatch.setenv("FLOOD_WORK_ROOT", str(work))
    monkeypatch.setattr(flood_processor, "run_analysis", lambda _parameters, _directory: (metadata, work))
    monkeypatch.setattr(flood_processor, "compact_result", lambda _metadata: {"status":"EXPLORATORY_ONLY"})

    class Store:
        def __init__(self): self.refs=[]
        def put(self, key, data, media, artifact_id):
            ref={"key":key,"byte_size":len(data),"media_type":media,"artifact_id":artifact_id}
            self.refs.append(ref)
            return SimpleNamespace(model_dump=lambda:ref)
    store=Store(); registry=ProcessorRegistry(); register(registry,store)
    handler=registry.resolve("flood","analysis")
    req=SimpleNamespace(parameters={},execution_id="execution-123")
    result=asyncio.run(handler(req,SimpleNamespace(check_cancelled=lambda:None)))
    assert result["status"] == "EXPLORATORY_ONLY"
    assert len(result["output_artifacts"]) == 1
    assert store.refs[0]["media_type"] == "application/geo+json"
    assert store.refs[0]["key"].endswith("potential-inundation.geojson")
