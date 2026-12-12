#!/usr/bin/env python3
"""Exploratory Sentinel-2 NDWI segmentation; invalid observations remain unknown."""
import json
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.warp import transform_geom
from shapely.geometry import shape, mapping
from shapely.ops import transform as geom_transform
from pyproj import Transformer

INPUT = Path("experiments/satellite/output/rasters")
OUTPUT = Path("experiments/satellite/output/water")
THRESHOLDS = (-0.1, 0.0, 0.1, 0.2, 0.3)
BAD_SCL = {0, 1, 3, 7, 8, 9, 10, 11}


def reflectance(values, scale, offset):
    return values.astype("float32") * scale + offset


def calculate_ndwi(green, nir, valid):
    denom = green + nir
    valid = valid & np.isfinite(green) & np.isfinite(nir) & np.isfinite(denom) & (denom != 0)
    out = np.full(green.shape, np.nan, dtype="float32")
    np.divide(green - nir, denom, out=out, where=valid)
    return out, valid


def pixel_area(transform):
    return abs(transform.a * transform.e - transform.b * transform.d)


def segment(ndwi, valid, threshold):
    mask = np.full(ndwi.shape, 255, dtype="uint8")
    mask[valid] = (ndwi[valid] > threshold).astype("uint8")
    return mask


def analyze(input_dir=INPUT, output_dir=OUTPUT, threshold=0.0):
    started = time.monotonic()
    output_dir = Path(output_dir); output_dir.mkdir(parents=True, exist_ok=True)
    names = ("green", "nir", "scl")
    datasets = [rasterio.open(Path(input_dir) / f"{name}.tif") for name in names]
    try:
        ref = datasets[0]
        for ds in datasets[1:]:
            if (ds.shape != ref.shape or ds.crs != ref.crs or ds.transform != ref.transform):
                raise ValueError("input rasters must have identical dimensions, CRS and affine transform")
        green_ds, nir_ds, scl_ds = datasets
        green_dn, nir_dn, scl = [ds.read(1) for ds in datasets]
        metadata = json.loads((Path(input_dir) / "metadata.json").read_text())
        gband = metadata["assets"]["green"]["raster_bands"][0]
        nband = metadata["assets"]["nir"]["raster_bands"][0]
        green = reflectance(green_dn, gband["scale"], gband["offset"])
        nir = reflectance(nir_dn, nband["scale"], nband["offset"])
        valid = (~green_ds.read_masks(1).astype(bool) == False) & (~nir_ds.read_masks(1).astype(bool) == False)
        valid &= ~np.isin(scl, list(BAD_SCL)) & (scl_ds.read_masks(1) > 0)
        ndwi, valid = calculate_ndwi(green, nir, valid)
        water = segment(ndwi, valid, threshold)
        area = pixel_area(ref.transform)
        valid_count = int(valid.sum()); water_count = int((water == 1).sum())
        footprint = int(valid.size) * area; valid_area = valid_count * area
        summary = {"scene_id": metadata["scene_id"], "observation_datetime": metadata["datetime"],
          "threshold": threshold, "threshold_is_exploratory": True, "threshold_sensitivity": {},
          "crs": ref.crs.to_string(), "transform": list(ref.transform), "dimensions": [ref.width, ref.height],
          "pixel_area_m2": area, "total_footprint_area_m2": footprint, "valid_pixels": valid_count,
          "invalid_pixels": int(valid.size-valid_count), "valid_area_m2": valid_area,
          "invalid_area_m2": footprint-valid_area, "valid_observation_percent": valid_count/valid.size*100,
          "water_pixels": water_count, "water_area_m2": water_count*area,
          "water_area_km2": water_count*area/1_000_000,
          "water_percent_of_valid": water_count/valid_count*100 if valid_count else None,
          "scl_valid_classes": [2,4,5,6], "scl_excluded_classes": sorted(BAD_SCL),
          "reflectance_conversion": {"green": {"scale": gband["scale"], "offset": gband["offset"]},
                                     "nir": {"scale": nband["scale"], "offset": nband["offset"]}},
          "limitations": ["Exploratory NDWI threshold; not independently validated.", "AOI includes non-lake land; detected water is not attributed exclusively to Powai Lake.", "No extrapolation into invalid/cloud-obscured pixels."]}
        for t in THRESHOLDS:
            count=int(((ndwi > t)&valid).sum())
            summary["threshold_sensitivity"][str(t)]={"water_pixels":count,"water_area_m2":count*area,"water_area_km2":count*area/1e6}
        profile=ref.profile.copy(); profile.update(count=1,compress="deflate")
        for filename, data, dtype, nodata in [("ndwi.tif",ndwi,"float32",np.nan),("water-mask.tif",water,"uint8",255)]:
            p=profile.copy();p.update(dtype=dtype,nodata=nodata)
            with rasterio.open(output_dir/filename,"w",**p) as dst: dst.write(data.astype(dtype),1)
        features=[]
        for geom,val in shapes(water,mask=(water==1),transform=ref.transform):
            geom4326=transform_geom(ref.crs,"EPSG:4326",geom)
            features.append({"type":"Feature","properties":{"class":"water","ndwi_threshold":threshold},"geometry":geom4326})
        (output_dir/"water-extent.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features}))
        summary["processing_seconds"]=round(time.monotonic()-started,3)
        (output_dir/"water-analysis.json").write_text(json.dumps(summary,indent=2)+"\n")
        colors=np.zeros((*water.shape,4),dtype="float32");colors[water==0]=[0.55,0.52,0.42,1];colors[water==1]=[0.0,0.35,0.9,1];colors[water==255]=[0.65,0.65,0.65,1]
        plt.imsave(output_dir/"water-preview.png",colors)
        (output_dir/"threshold-sensitivity.json").write_text(json.dumps(summary["threshold_sensitivity"],indent=2)+"\n")
        return summary
    finally:
        for ds in datasets: ds.close()


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--threshold",type=float,default=0.0);a=p.parse_args()
    print(json.dumps(analyze(threshold=a.threshold),indent=2))
