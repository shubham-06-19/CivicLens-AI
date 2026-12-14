"""Process one or two locally acquired S5P-PAL AER_OT products."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from app.domains.atmosphere.aot import read_granule
from app.domains.atmosphere.analysis import MMR_BOUNDS, summarize, write_outputs


def run(manifest_path: Path, output: Path) -> dict:
    manifest = json.loads(manifest_path.read_text())
    downloads = manifest.get("downloads", [])
    if not 1 <= len(downloads) <= 2:
        raise ValueError("Expected one or two acquired source observations")
    started = time.monotonic()
    loaded = []
    for item in downloads:
        granule = read_granule(item["path"], item["scene_id"], item["observed_at"])
        result = summarize(granule, tuple(manifest.get("aoi_bbox_wgs84", MMR_BOUNDS)))
        loaded.append((granule, result))
    loaded.sort(key=lambda pair: pair[0].observed_at)
    baseline = loaded[-2] if len(loaded) == 2 else None
    event, event_result = loaded[-1]
    if baseline:
        write_outputs(baseline[0], baseline[1], output / "observation-a")
    written = write_outputs(event, event_result, output / "observation-b",
                            baseline[0] if baseline else None,
                            baseline[1] if baseline else None,
                            tuple(manifest.get("aoi_bbox_wgs84", MMR_BOUNDS)))
    for path in written["files"]:
        written["analysis"].setdefault("artifacts", []).append({"path": path})
    written["analysis"]["processing_duration_seconds"] = round(time.monotonic() - started, 3)
    written["analysis"]["observations"] = [{
        "role": "baseline" if index == 0 and len(loaded) == 2 else "event",
        "scene_id": source.scene_id, "observation_time_utc": source.observed_at,
        "wavelength_nm": source.wavelength_nm, "units": source.units,
        "statistics": result["statistics"], "source_pixel_statistics": result["source_pixel_statistics"]}
        for index, (source, result) in enumerate(loaded)]
    (output / "observation-b" / "analysis.json").write_text(json.dumps(written["analysis"], indent=2, allow_nan=False))
    return written["analysis"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path(__file__).parent / "output" / "acquisition-manifest.json")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "output" / "analysis")
    args = parser.parse_args()
    result = run(args.manifest, args.output)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
