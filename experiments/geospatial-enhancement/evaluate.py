"""Reprocess local real observations. No network is used unless --development-live is set."""
import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom

from app.domains.water.analysis import analyze_arrays, align_categorical, comparison_metrics
from app.domains.heat.analysis import analyze_rasters
from app.domains.flood.analysis_runner import run_analysis
from app.domains.atmosphere.aot import read_granule
from app.domains.atmosphere.analysis import summarize, write_outputs


def read_json(path):
    return json.loads(path.read_text())


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def water(root, out):
    bbox = [72.895, 19.115, 72.925, 19.140]
    geom = {"type": "Polygon", "coordinates": [[[bbox[0], bbox[1]], [bbox[2], bbox[1]],
            [bbox[2], bbox[3]], [bbox[0], bbox[3]], [bbox[0], bbox[1]]]]}
    summaries, masks, profiles = [], [], []
    for index, directory in enumerate((root / "rasters", root / "historical/observation-b/rasters")):
        meta = read_json(directory / "metadata.json")
        arrays, valid, bands = {}, {}, {}
        for name in ("green", "nir", "scl"):
            with rasterio.open(directory / (name + ".tif")) as src:
                arrays[name], valid[name] = src.read(1), src.read_masks(1)
                if name == "green":
                    profile = src.profile.copy()
                    inside = geometry_mask([transform_geom("EPSG:4326", src.crs, geom)],
                        out_shape=arrays[name].shape, transform=src.transform, invert=True)
            bands[name] = meta["assets"][name]["raster_bands"][0]
        scene = {"scene_id": meta["scene_id"], "datetime": meta["datetime"], "bbox_wgs84": bbox}
        target = out / ("water-" + str(index))
        summary = analyze_arrays(arrays["green"], arrays["nir"], arrays["scl"],
            valid["green"], valid["nir"], valid["scl"], profile,
            bands["green"]["scale"], bands["green"]["offset"], bands["nir"]["scale"],
            bands["nir"]["offset"], scene, target, geometry_mask=inside)
        with rasterio.open(target / "water-mask.tif") as src:
            masks.append(src.read(1))
            profiles.append(src.profile.copy())
        # Saved baseline output lives separately from source rasters.
        old = (root / "water/water-analysis.json" if index == 0 else directory.parent / "water/water-analysis.json")
        prior = read_json(old) if old.exists() else {}
        summaries.append({"scene": meta["scene_id"], "prior_valid": prior.get("valid_pixels"),
            "prior_water_area_m2": prior.get("water_area_m2"), "valid": summary["valid_pixels"],
            "water_area_m2": summary["water_area_m2"], "invalid_reflectance": summary["invalid_reflectance_pixels"],
            "out_of_range": summary["ndwi_out_of_range_pixels"], "sensitivity": summary["threshold_sensitivity"]})
    if any(profiles[0][k] != profiles[1][k] for k in ("crs", "transform", "width", "height")):
        masks[1] = align_categorical(masks[1], profiles[1], profiles[0])
    return {"observations": summaries, "comparison": comparison_metrics(*masks, profiles[0]["transform"])}


def heat(root, out):
    r, v = root / "heat/rasters", root / "heat/vegetation"
    bbox = [72.895, 19.115, 72.925, 19.140]
    aoi = {"type": "Polygon", "coordinates": [[[bbox[0], bbox[1]], [bbox[2], bbox[1]],
           [bbox[2], bbox[3]], [bbox[0], bbox[3]], [bbox[0], bbox[1]]]]}
    result = analyze_rasters(temperature_path=r/"surface-temperature-k.tif",
        uncertainty_path=r/"surface-temperature-uncertainty-k.tif", qa_path=r/"qa-pixel.tif",
        red_path=v/"red.tif", nir_path=v/"nir.tif", scl_path=v/"scl.tif",
        output_dir=out/"heat", thermal_metadata=read_json(r/"metadata.json"),
        vegetation_metadata=read_json(v/"metadata.json"), aoi_geojson=aoi)
    prior = read_json(root/"heat/analysis/analysis.json")
    return {"prior": {k: prior.get(k) for k in ("valid_pixels", "valid_coverage_percent",
                       "relative_hotspot_population", "hotspot_temperature_threshold_c",
                       "hotspot_pixels", "hotspot_area_m2", "vegetation")},
            "enhanced": {k: result[k] for k in ("landsat", "sentinel2", "relative_hotspot",
                         "hot_low_vegetation_overlap", "diagnostics")}}


def flood(rasters, out):
    os.environ["FLOOD_RASTER_DIR"] = str(rasters)
    os.environ["FLOOD_EXPERIMENTS_DIR"] = str(Path("experiments/satellite").resolve())
    prior = read_json(rasters.parent / "analysis/flood-analysis.json")
    result, _ = run_analysis({}, out / "flood")
    return {"prior": prior["classification"]["areas"]["potential_new_inundation_area"],
            "enhanced": result["classification"]["areas"]["potential_new_inundation_area"],
            "spatial_support": {k: v for k, v in result["spatial_support"].items() if k != "geometry_screen"},
            "valid": result["classification"]["areas"]["valid_analysis_area"]}


def atmosphere(source, out):
    files = sorted(source.glob("*.nc"))
    if len(files) != 2:
        raise ValueError("Expected two cached AOT granules")
    # Dates and scene IDs are taken from product filenames.
    import re
    from datetime import datetime, timezone
    granules = []
    for p in files:
        match = re.search(r"(\d{8}T\d{6})", p.name)
        if not match:
            raise ValueError("Missing observation timestamp")
        stamp = datetime.strptime(match.group(1), "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc).isoformat()
        granules.append(read_granule(p, p.stem, stamp))
    results = [summarize(g) for g in granules]
    written = write_outputs(granules[1], results[1], out/"atmosphere", granules[0], results[0])
    return {"statistics": [r["statistics"] for r in results], "comparison": written["analysis"]["comparison"]}


def development(out):
    from app.domains.development.acquisition import search, select_pair, acquire
    from app.domains.development.processor import align
    from app.domains.development.analysis import analyze
    from shapely.geometry import box, mapping
    bbox = [72.895, 19.115, 72.925, 19.140]
    a, b = select_pair(search(bbox, "2025-03-12"), search(bbox, "2025-03-22"))
    first, second = acquire(a, bbox, mapping(box(*bbox))), acquire(b, bbox, mapping(box(*bbox)))
    scenes = [{"id": f["id"], "datetime": f["properties"]["datetime"],
               "platform": f["properties"].get("platform"),
               "relative_orbit": f["properties"].get("sat:relative_orbit"),
               "orbit_state": f["properties"].get("sat:orbit_state"),
               "processing_baseline": f["properties"].get("s2:processing_baseline"),
               "calibration": obs[4]} for f, obs in ((a, first), (b, second))]
    later = align(second, first[2])
    result = analyze((first[0], first[1]), later, first[2], first[3], scenes, out/"development")
    # Compare with the committed baseline implementation on the exact same pixels.
    import subprocess
    import tempfile
    import types
    source = subprocess.check_output(["git", "show",
        "c669dad476d1fabc92b2a2d09555cb58a7183f15:processor/app/domains/development/analysis.py"], text=True)
    baseline = types.ModuleType("development_baseline")
    exec(compile(source, "development_baseline", "exec"), baseline.__dict__)
    with tempfile.TemporaryDirectory(prefix="development-baseline-") as tmp:
        previous = baseline.analyze((first[0], first[1]), later, first[2], first[3], scenes, tmp, 0.10)
    return {"baseline_counts": previous["counts"], "baseline_areas_m2": previous["areas_m2"],
            "enhanced": result, "same_class_counts": previous["counts"] == result["counts"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--satellite-root", type=Path, required=True)
    parser.add_argument("--flood-rasters", type=Path, required=True)
    parser.add_argument("--atmosphere-source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--development-live", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = {}
    tasks = [("water", lambda: water(args.satellite_root, args.output)),
             ("heat", lambda: heat(args.satellite_root, args.output)),
             ("flood", lambda: flood(args.flood_rasters, args.output)),
             ("atmosphere", lambda: atmosphere(args.atmosphere_source, args.output))]
    if args.development_live:
        tasks.append(("development", lambda: development(args.output)))
    for name, task in tasks:
        start = time.monotonic()
        try:
            report[name] = {"result": task()}
        except Exception as exc:
            report[name] = {"error_type": type(exc).__name__, "status": "NOT_EXECUTED_OR_FAILED"}
            print(name, type(exc).__name__, flush=True)
        report[name]["seconds"] = round(time.monotonic() - start, 3)
        write_json(args.output / "evaluation.json", report)
    print(json.dumps({k: {x: v for x, v in r.items() if x != "result"} for k, r in report.items()}, indent=2))
    if any("error_type" in r for r in report.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
