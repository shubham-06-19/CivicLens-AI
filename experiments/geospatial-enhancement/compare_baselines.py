"""Run the committed baseline on the same cached inputs as evaluate.py."""
import argparse
import json
import subprocess
import tempfile
import types
from pathlib import Path

import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom

BASE = "c669dad476d1fabc92b2a2d09555cb58a7183f15"


def baseline(domain):
    module = types.ModuleType("baseline_" + domain)
    module.__package__ = "app.domains." + domain
    source = subprocess.check_output(["git", "show",
        f"{BASE}:processor/app/domains/{domain}/analysis.py"], text=True)
    exec(compile(source, module.__name__, "exec"), module.__dict__)
    return module


def read(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--satellite-root", type=Path, required=True)
    parser.add_argument("--atmosphere-source", type=Path, required=True)
    parser.add_argument("--enhanced", type=Path, required=True)
    args = parser.parse_args()
    result = {}
    bbox = [72.895, 19.115, 72.925, 19.140]
    aoi = {"type": "Polygon", "coordinates": [[[bbox[0], bbox[1]], [bbox[2], bbox[1]],
           [bbox[2], bbox[3]], [bbox[0], bbox[3]], [bbox[0], bbox[1]]]]}
    with tempfile.TemporaryDirectory(prefix="civiclens-baselines-") as temp:
        temp = Path(temp)
        water = baseline("water")
        rows = []
        for i, folder in enumerate((args.satellite_root/"rasters", args.satellite_root/"historical/observation-b/rasters")):
            meta = read(folder/"metadata.json")
            bands, masks = {}, {}
            for name in ("green", "nir", "scl"):
                with rasterio.open(folder/(name+".tif")) as src:
                    bands[name], masks[name] = src.read(1), src.read_masks(1)
                    if name == "green":
                        profile = src.profile.copy()
                        inside = geometry_mask([transform_geom("EPSG:4326", src.crs, aoi)],
                            out_shape=bands[name].shape, transform=src.transform, invert=True)
            g, n = (meta["assets"][k]["raster_bands"][0] for k in ("green", "nir"))
            old = water.analyze_arrays(bands["green"], bands["nir"], bands["scl"], masks["green"],
                masks["nir"], masks["scl"], profile, g["scale"], g["offset"], n["scale"], n["offset"],
                {"scene_id": meta["scene_id"], "datetime": meta["datetime"]}, temp/str(i), geometry_mask=inside)
            new = read(args.enhanced/("water-"+str(i))/"water-analysis.json")
            rows.append({"scene": meta["scene_id"], "baseline_valid": old["valid_pixels"],
                         "enhanced_valid": new["valid_pixels"], "baseline_water_m2": old["water_area_m2"],
                         "enhanced_water_m2": new["water_area_m2"]})
        result["water_same_inputs"] = rows
        r, v = args.satellite_root/"heat/rasters", args.satellite_root/"heat/vegetation"
        heat = baseline("heat").analyze_rasters(temperature_path=r/"surface-temperature-k.tif",
            uncertainty_path=r/"surface-temperature-uncertainty-k.tif", qa_path=r/"qa-pixel.tif",
            red_path=v/"red.tif", nir_path=v/"nir.tif", scl_path=v/"scl.tif", output_dir=temp/"heat",
            thermal_metadata=read(r/"metadata.json"), vegetation_metadata=read(v/"metadata.json"), aoi_geojson=aoi)
        enhanced = read(args.enhanced/"heat/analysis.json")
        result["heat_same_inputs"] = {name: {"threshold_c": x["relative_hotspot"]["threshold_c"],
            "hotspot_pixels": x["relative_hotspot"]["pixels"],
            "overlap_pixels": x["hot_low_vegetation_overlap"]["pixels"]}
            for name, x in (("baseline", heat), ("enhanced", enhanced))}
        from app.domains.atmosphere.aot import read_granule
        from datetime import datetime, timezone
        import re
        gs = []
        for f in sorted(args.atmosphere_source.glob("*.nc")):
            stamp = datetime.strptime(re.search(r"(\d{8}T\d{6})", f.name).group(1),
                                      "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc).isoformat()
            gs.append(read_granule(f, f.stem, stamp))
        mod = baseline("atmosphere")
        grids = [mod.summarize(g) for g in gs]
        old = mod.write_outputs(gs[1], grids[1], temp/"atmosphere", gs[0], grids[0])["analysis"]["comparison"]
        new = read(args.enhanced/"atmosphere/analysis.json")["comparison"]
        result["atmosphere_same_inputs"] = {"baseline_common_cells": old["comparable_cells"],
            "baseline_mean": old["change_mean"], "enhanced_common_cells": new["comparable_cells"],
            "enhanced_mean": new["change_mean"], "status": new["support"]["status"]}
    (args.enhanced/"baseline-comparison.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
