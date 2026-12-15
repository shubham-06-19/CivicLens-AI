"""Operator-run real-data validation; requires Earth Search and COG access."""
import argparse
import hashlib
import json
import os
import tempfile
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import rasterio
from rasterio.io import MemoryFile
from shapely.geometry import box, mapping, shape

from app.core.artifacts import LocalArtifactStore
from app.core.models import ArtifactRef
from .processor import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-cache", required=True, type=Path)
    parser.add_argument("--event-cache", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    started = time.monotonic()
    ids = ("S2C_43QBB_20250312_0_L2A", "S2C_43QBB_20250322_0_L2A")
    bbox = [72.895, 19.115, 72.925, 19.140]
    request = SimpleNamespace(job_id=str(uuid.uuid4()), execution_id=str(uuid.uuid4()),
        parameters={"geometry": mapping(box(*bbox)), "baselineDate": "2025-03-12",
                    "eventDate": "2025-03-22", "threshold": 0.1, "maxCloudCover": 20})
    previous = os.environ.get("DEVELOPMENT_CACHE_ROOT")
    with tempfile.TemporaryDirectory(prefix="development-cache-") as tmp:
        for scene, path in zip(ids, (args.baseline_cache, args.event_cache)):
            if not path.is_dir():
                raise ValueError(f"Missing cache directory for {scene}")
            (Path(tmp) / scene).symlink_to(path.resolve(), target_is_directory=True)
        os.environ["DEVELOPMENT_CACHE_ROOT"] = tmp
        try:
            store = LocalArtifactStore(args.output)
            result = run(request, store)
        finally:
            if previous is None:
                os.environ.pop("DEVELOPMENT_CACHE_ROOT", None)
            else:
                os.environ["DEVELOPMENT_CACHE_ROOT"] = previous
    summary = result["summary"]
    assert tuple(s["id"] for s in summary["scenes"]) == ids
    assert sum(summary["counts"][k] for k in ("stable", "changed", "built_up_candidate", "unknown")) == summary["inside_pixels"]
    assert summary["valid_pixels"] + summary["counts"]["unknown"] == summary["inside_pixels"]
    assert abs(sum(summary["areas_m2"].values()) - summary["inside_pixels"] * summary["pixel_area_m2"]) < 1e-6
    expected = {"analysis.json", "change-mask.tif", "ndbi-change.tif", "change.geojson", "comparison.png",
                "baseline-ndbi.png", "event-ndbi.png", "change-overlay.png"}
    artifacts = []
    for raw in result["output_artifacts"]:
        ref = ArtifactRef.model_validate(raw)
        data = store.read(ref)  # Checks byte size and SHA-256.
        name = Path(ref.key).name
        if name.endswith(".tif"):
            with MemoryFile(data) as mem, mem.open() as ds:
                assert ds.width == summary["grid"]["width"] and ds.height == summary["grid"]["height"]
                assert str(ds.crs) == summary["grid"]["crs"]
        elif name.endswith(".geojson"):
            for feature in json.loads(data)["features"]:
                geom = shape(feature["geometry"])
                assert geom.is_valid and not geom.is_empty
                west, south, east, north = geom.bounds
                assert -180 <= west <= east <= 180 and -90 <= south <= north <= 90
        artifacts.append({"name": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    assert {a["name"] for a in artifacts} == expected
    print(json.dumps({"duration_seconds": round(time.monotonic() - started, 3),
        "summary": summary, "artifacts": artifacts}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
