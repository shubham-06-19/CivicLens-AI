"""Heat processor plugin; foundation registry integration is intentionally explicit."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

from app.core.errors import ProcessorError
from app.core.artifacts import LocalArtifactStore
from .acquisition import acquire
from .analysis import analyze_rasters
from .request import validate_heat_parameters

SUPPORTED_FILES = ("analysis.json", "temperature-celsius.tif", "temperature-uncertainty-k.tif",
                   "ndvi.tif", "hotspot-mask.tif", "hot-low-vegetation-mask.tif",
                   "quality-mask.tif", "hotspots.geojson", "hot-low-vegetation.geojson",
                   "temperature-overlay.png", "ndvi-overlay.png", "hotspot-overlay.png",
                   "hot-low-vegetation-overlay.png", "heat-preview.png")
ARTIFACT_STORE = LocalArtifactStore(os.getenv("ARTIFACT_ROOT", "/var/lib/civiclens/artifacts"),
                                    int(os.getenv("MAX_ARTIFACT_BYTES", str(512 * 1024 * 1024))))


def _validate_request(parameters: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    try:
        return validate_heat_parameters(parameters)
    except ValueError as error:
        raise ProcessorError("HEAT_REQUEST_INVALID", str(error)) from None


def _source_paths(params: dict[str, Any], workspace: Path) -> tuple[dict[str, Path], dict[str, Any], dict[str, Any]]:
    root = Path(params.get("localInputRoot") or os.getenv("HEAT_INPUT_ROOT", ""))
    if not root.is_dir():
        raise ProcessorError("HEAT_INPUT_UNAVAILABLE", "Heat local input rasters are unavailable")
    thermal_dir = root / "rasters"; vegetation_dir = root / "vegetation"
    try:
        thermal = json.loads((thermal_dir / "metadata.json").read_text())
        vegetation = json.loads((vegetation_dir / "metadata.json").read_text())
    except (OSError, json.JSONDecodeError):
        raise ProcessorError("HEAT_METADATA_UNAVAILABLE", "Heat source metadata is unavailable or invalid") from None
    required = {
        "temperature_path": thermal_dir / "surface-temperature-k.tif",
        "uncertainty_path": thermal_dir / "surface-temperature-uncertainty-k.tif",
        "qa_path": thermal_dir / "qa-pixel.tif",
        "red_path": vegetation_dir / "red.tif", "nir_path": vegetation_dir / "nir.tif",
        "scl_path": vegetation_dir / "scl.tif",
    }
    if not all(path.is_file() for path in required.values()):
        raise ProcessorError("HEAT_RASTER_UNAVAILABLE", "One or more required Heat rasters are missing")
    return required, thermal, vegetation


def execute_heat(parameters: dict[str, Any], output: Path) -> dict[str, Any]:
    """Run an analysis against staged inputs or make a bounded provider acquisition."""
    start, end, aoi = _validate_request(parameters)
    bbox = parameters.get("aoiBbox")
    if not (isinstance(bbox, list) and len(bbox) == 4):
        from shapely.geometry import shape
        bbox = list(shape(aoi).bounds)
    local_root = parameters.get("localInputRoot") or os.getenv("HEAT_INPUT_ROOT")
    if parameters.get("acquire") is True:
        acquisition = acquire(output / "source", bbox, start, end,
                              float(parameters.get("maximumCloudPercent", 20)),
                              parameters.get("vegetationSceneId"))
        # Acquisition outputs are normalized into the analysis folder contract.
        root = output / "source"
        thermaldir, vegdir = root / "rasters", root / "vegetation"
        meta_landsat = {"scene_id": acquisition["scene_id"], "provider": acquisition["provider"],
                        "collection": acquisition["collection"], "observation_datetime": acquisition["observation_datetime"]}
        meta_sentinel = acquisition["sentinel2"]
        paths = {"temperature_path": thermaldir / "surface-temperature-k.tif",
                 "uncertainty_path": thermaldir / "surface-temperature-uncertainty-k.tif",
                 "qa_path": thermaldir / "qa-pixel.tif", "red_path": vegdir / "red.tif",
                 "nir_path": vegdir / "nir.tif", "scl_path": vegdir / "scl.tif"}
    else:
        paths, meta_landsat, meta_sentinel = _source_paths({**parameters, "localInputRoot": local_root}, output)
        acquisition = {"provider": meta_landsat.get("provider"), "scene_id": meta_landsat.get("scene_id")}
    summary = analyze_rasters(**paths, output_dir=output / "analysis", thermal_metadata=meta_landsat,
                              vegetation_metadata=meta_sentinel, aoi_geojson=aoi,
                              temperature_percentile=float(parameters.get("temperaturePercentile", 90)),
                              vegetation_percentile=float(parameters.get("vegetationPercentile", 25)),
                              max_uncertainty_k=float(parameters.get("maximumUncertaintyK", 3)),
                              max_temporal_offset_days=int(parameters.get("maximumTemporalOffsetDays", 5)))
    summary["acquisition"] = {"provider": acquisition.get("provider"), "scene_id": acquisition.get("scene_id"),
                              "real_data": True}
    (output / "analysis" / "analysis.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    return summary


async def heat_analysis(request: Any, context: Any) -> dict[str, Any]:
    params = dict(request.parameters)
    work = Path(tempfile.mkdtemp(prefix="heat-"))
    try:
        summary = execute_heat(params, work)
        output = work / "analysis"
        artifacts = []
        for filename in SUPPORTED_FILES:
            path = output / filename
            if path.is_file():
                ref = ARTIFACT_STORE.put(f"{request.job_id}/heat/{filename}", path.read_bytes(),
                                        "image/png" if filename.endswith(".png") else
                                        "application/geo+json" if filename.endswith(".geojson") else
                                        "application/json" if filename.endswith(".json") else "image/tiff",
                                        f"heat-{request.execution_id}-{filename}")
                artifacts.append(ref.model_dump())
        provenance = [
            {"sourceProvider": "USGS Landsat Collection 2 via " + str(summary["landsat"].get("provider")),
             "sourceId": summary["landsat"].get("scene_id"),
             "observedAt": summary["landsat"].get("observation_datetime"),
             "licenseId": "USGS Landsat Collection 2 public domain",
             "attribution": "USGS Landsat Collection 2 Level-2", "kind": "thermal_observation"},
            {"sourceProvider": "Element 84 Earth Search", "sourceId": summary["sentinel2"].get("scene_id"),
             "observedAt": summary["sentinel2"].get("observation_datetime"),
             "licenseId": "Sentinel-2 data terms; verify collection-specific license before redistribution",
             "attribution": "Copernicus Sentinel-2 L2A", "kind": "vegetation_observation"},
        ]
        findings = [{"findingType": "relative_heat_and_vegetation", "status": "exploratory",
                     "geometryGeoJson": None, "properties": summary,
                     "validCoverage": summary["landsat"]["quality"]["coverage_percent"] / 100.0,
                     "uncertainty": {"thermal": summary["landsat"]["uncertainty_statistics_k"],
                                     "temporalCompatible": summary["sentinel2"]["temporally_compatible"]},
                     "algorithmId": summary["algorithm_id"], "algorithmVersion": summary["algorithm_version"],
                     "evidence": [{**item, "artifactKey": next((a["key"] for a in artifacts if a["key"].endswith("analysis.json")), None),
                                   "details": {"status": "EXPLORATORY_ONLY"}} for item in provenance]}]
        return {"summary": summary, "findings": findings, "provenance": provenance,
                "output_artifacts": artifacts}
    except ProcessorError:
        raise
    except (OSError, ValueError, KeyError) as exc:
        raise ProcessorError("HEAT_ANALYSIS_FAILED", "Heat analysis inputs or parameters are invalid") from exc
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)


def register(registry: Any) -> None:
    """Call from foundation registry bootstrap: register(registry)."""
    registry.register("heat", "analysis", heat_analysis)
