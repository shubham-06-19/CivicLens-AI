"""Flood-domain adapter around the validated EOS-04 PoC implementation.

The adapter owns input selection and output packaging. Scientific transforms stay
in experiments/satellite/flood_detection.py to avoid maintaining a fork.
"""
from __future__ import annotations

import importlib.util
import json
import os
import tempfile
from pathlib import Path
from typing import Any

BASELINE_ID = "E04_SAR_MRS_22MAY2024_143233755667_12533_STUC00ZTD_16054_6_DH_D_R_N27672_E095662"
EVENT_ID = "E04_SAR_MRS_25JUN2024_177233750989_13047_STUC00ZTD_16870_6_DH_D_R_N27672_E095655"
_FILTERS = {"none", "median3-db"}


def validate_selection(parameters: dict[str, Any]) -> dict[str, Any]:
    """Accept only the acquired, geometry-assessed observation pair and PoC controls."""
    if parameters.get("baselineSceneId", BASELINE_ID) != BASELINE_ID:
        raise ValueError("unsupported Flood baseline scene")
    if parameters.get("eventSceneId", EVENT_ID) != EVENT_ID:
        raise ValueError("unsupported Flood event scene")
    tolerance = parameters.get("incidenceToleranceDeg", 2.0)
    if isinstance(tolerance, bool) or tolerance not in (1, 1.0, 2, 2.0, 3, 3.0):
        raise ValueError("incidenceToleranceDeg must be 1, 2, or 3")
    filter_name = parameters.get("speckleFilter", "median3-db")
    if filter_name not in _FILTERS:
        raise ValueError("unsupported speckle filter")
    offset = parameters.get("waterThresholdOffsetDb", 0.0)
    percentile = parameters.get("changePercentile", 95.0)
    if isinstance(offset, bool) or offset not in (-1, -1.0, 0, 0.0, 1, 1.0):
        raise ValueError("waterThresholdOffsetDb must be -1, 0, or 1")
    if isinstance(percentile, bool) or percentile not in (90, 90.0, 95, 95.0, 99, 99.0):
        raise ValueError("changePercentile must be 90, 95, or 99")
    return {
        "baselineSceneId": BASELINE_ID, "eventSceneId": EVENT_ID,
        "incidenceToleranceDeg": float(tolerance), "speckleFilter": filter_name,
        "waterThresholdOffsetDb": float(offset), "changePercentile": float(percentile),
    }


def _required_roots() -> tuple[Path, Path]:
    experiments = Path(os.environ.get("FLOOD_EXPERIMENTS_DIR", "experiments/satellite")).resolve()
    rasters = Path(os.environ.get("FLOOD_RASTER_DIR", "experiments/satellite/output/flood/rasters")).resolve()
    algorithm = (experiments / "flood_detection.py").resolve()
    if not algorithm.is_file() or not algorithm.is_relative_to(experiments):
        raise RuntimeError("configured Flood experiment code is unavailable")
    for required in ("replacement-20240522-hh.tif", "replacement-20240522-hv.tif",
                     "replacement-20240522-quality-mask.tif", "replacement-20240522-lia.tif",
                     "event-hh.tif", "event-hv.tif", "event-quality-mask.tif", "event-lia.tif",
                     "replacement-20240522-metadata.json", "metadata.json"):
        if not (rasters / required).is_file():
            raise RuntimeError("required acquired Flood input is unavailable: " + required)
    return experiments, rasters


def _load_algorithm(experiments: Path):
    path = experiments / "flood_detection.py"
    spec = importlib.util.spec_from_file_location("civiclens_flood_detection", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Flood algorithm module could not be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_analysis(parameters: dict[str, Any], output_dir: Path | None = None) -> tuple[dict[str, Any], Path]:
    selected = validate_selection(parameters)
    experiments, rasters = _required_roots()
    module = _load_algorithm(experiments)
    target = Path(output_dir or tempfile.mkdtemp(prefix="civiclens-flood-"))
    target.mkdir(parents=True, exist_ok=True)
    module.ROOT = rasters
    module.OUTPUT = target
    module.BASE_PREFIX = "replacement-20240522"
    result = module.analyze(
        selected["incidenceToleranceDeg"], selected["speckleFilter"],
        selected["waterThresholdOffsetDb"], selected["changePercentile"],
    )
    from .reliability import write_diagnostics
    result["spatial_support"] = write_diagnostics(target, result)
    result["status"] = "EXPLORATORY_ONLY"
    return result, target


def compact_result(metadata: dict[str, Any]) -> dict[str, Any]:
    """Return bounded numeric outputs; the full sensitivity grid stays an artifact."""
    classification = metadata["classification"]
    areas = classification["areas"]
    return {
        "status": "EXPLORATORY_ONLY",
        "sourceScenes": metadata["source_scenes"],
        "grid": metadata["input_validation"].get("grid"),
        "pixelAreaM2": metadata["pixel_area_m2"],
        "validAnalysisArea": areas["valid_analysis_area"],
        "validCoveragePercent": metadata["input_validation"]["common_valid_observation_coverage_percent_of_aoi_pixels"],
        "unknownObservationArea": areas["unknown_observation_area"],
        "counts": classification["counts"],
        "potentialNewInundationArea": areas["potential_new_inundation_area"],
        "potentialWaterLossArea": areas["potential_water_loss_area"],
        "unresolvedTransitionArea": areas["unresolved_transition_area"],
        "waterThresholds": metadata["water_thresholds"],
        "spatialSupport": metadata.get("spatial_support"),
        "limitations": metadata["limitations"],
    }
