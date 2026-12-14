"""Run the established March 2025 cached Powai Heat inputs without downloads."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from .analysis import analyze_rasters

POWAI_AOI = {"type": "Polygon", "coordinates": [[[72.895, 19.115], [72.925, 19.115],
    [72.925, 19.140], [72.895, 19.140], [72.895, 19.115]]]}

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-root", default="experiments/satellite/output/heat")
    parser.add_argument("--output-root", default="experiments/satellite/output/heat")
    parser.add_argument("--start-date", default="2025-03-01")
    parser.add_argument("--end-date", default="2025-05-31")
    args = parser.parse_args()
    root=Path(args.input_root); rasters=root/"rasters"; vegetation=root/"vegetation"
    thermal_meta=json.loads((rasters/"metadata.json").read_text())
    vegetation_meta=json.loads((vegetation/"metadata.json").read_text())
    summary = analyze_rasters(temperature_path=rasters/"surface-temperature-k.tif",
        uncertainty_path=rasters/"surface-temperature-uncertainty-k.tif",qa_path=rasters/"qa-pixel.tif",
        red_path=vegetation/"red.tif",nir_path=vegetation/"nir.tif",scl_path=vegetation/"scl.tif",
        output_dir=Path(args.output_root)/"analysis",thermal_metadata=thermal_meta,
        vegetation_metadata=vegetation_meta,aoi_geojson=POWAI_AOI)
    print(json.dumps(summary, indent=2, allow_nan=False))

if __name__ == "__main__": main()
