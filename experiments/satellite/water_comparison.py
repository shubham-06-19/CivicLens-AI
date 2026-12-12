#!/usr/bin/env python3
"""Compare two classified water masks on their common valid observation area."""
import json
import time
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import shapes
from rasterio.warp import reproject, transform_geom

OLDER = Path("experiments/satellite/output/water")
NEWER = Path("experiments/satellite/output/historical/observation-b/water")
OUTPUT = Path("experiments/satellite/output/historical/comparison")

# Output labels: 0 stable non-water, 1 stable water, 2 expansion, 3 depletion, 255 unknown.
UNKNOWN, STABLE_NONWATER, STABLE_WATER, EXPANSION, DEPLETION = 255, 0, 1, 2, 3


def pixel_area(transform):
    return abs(transform.a * transform.e - transform.b * transform.d)


def classify_changes(older, newer):
    if older.shape != newer.shape:
        raise ValueError("aligned water masks must have identical shapes")
    common = (older != UNKNOWN) & (newer != UNKNOWN)
    change = np.full(older.shape, UNKNOWN, dtype="uint8")
    ov, nv = older == 1, newer == 1
    change[common & ~ov & ~nv] = STABLE_NONWATER
    change[common & ov & nv] = STABLE_WATER
    change[common & ~ov & nv] = EXPANSION
    change[common & ov & ~nv] = DEPLETION
    return change, common


def comparison_metrics(older, newer, transform):
    change, common = classify_changes(older, newer)
    total = older.size
    if not common.any():
        raise ValueError("observations have no common valid pixels")
    area = pixel_area(transform)
    count = lambda code: int(np.count_nonzero(change == code))
    a_water, b_water = int(np.count_nonzero((older == 1) & common)), int(np.count_nonzero((newer == 1) & common))
    expansion, depletion = count(EXPANSION), count(DEPLETION)
    earlier_area, later_area = a_water*area, b_water*area
    expansion_area, depletion_area = expansion*area, depletion*area
    net = later_area-earlier_area
    if not np.isclose(net, expansion_area-depletion_area, atol=1e-7):
        raise AssertionError("water change conservation identity failed")
    return change, common, {"pixel_area_m2": area, "total_pixels": total,
      "comparable_pixels": int(common.sum()), "comparable_observation_area_m2": total*area,
      "common_valid_area_m2": int(common.sum())*area,
      "common_valid_coverage_percent": float(common.sum()/total*100),
      "earlier_water_pixels_common_area": a_water,"later_water_pixels_common_area": b_water,
      "earlier_water_area_m2": earlier_area,"later_water_area_m2": later_area,
      "stable_water_area_m2": count(STABLE_WATER)*area,"expansion_area_m2": expansion_area,
      "depletion_area_m2": depletion_area,"net_change_m2": net,"absolute_change_m2": abs(net),
      "percentage_change": (net/earlier_area*100) if earlier_area else None,
      "conservation_identity_valid": True}


def _read(path):
    ds = rasterio.open(path)
    arr = ds.read(1)
    return ds, arr


def _aligned_to(arr, src, ref):
    dst = np.full((ref.height, ref.width), UNKNOWN, dtype="uint8")
    reproject(arr, dst, src_transform=src.transform, src_crs=src.crs,
              src_nodata=255, dst_transform=ref.transform, dst_crs=ref.crs,
              dst_nodata=UNKNOWN, resampling=Resampling.nearest)
    return dst


def compare(older_dir=OLDER, newer_dir=NEWER, output_dir=OUTPUT):
    started = time.monotonic()
    older_dir, newer_dir, output_dir = Path(older_dir), Path(newer_dir), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    old_meta = json.loads((older_dir / "water-analysis.json").read_text())
    new_meta = json.loads((newer_dir / "water-analysis.json").read_text())
    if old_meta["threshold"] != new_meta["threshold"]:
        raise ValueError("water masks use different thresholds")
    if datetime.fromisoformat(old_meta["observation_datetime"].replace("Z", "+00:00")) > datetime.fromisoformat(new_meta["observation_datetime"].replace("Z", "+00:00")):
        older_dir, newer_dir, old_meta, new_meta = newer_dir, older_dir, new_meta, old_meta
    old_ds, old = _read(older_dir / "water-mask.tif")
    new_ds, new = _read(newer_dir / "water-mask.tif")
    try:
        # Both masks use the same selected AOI; if pixel grids differ, reproject the newer categorical mask.
        if old_ds.crs != new_ds.crs:
            raise ValueError("observation CRS differs; explicit same-area reprojection is required")
        if old_ds.shape != new_ds.shape or old_ds.transform != new_ds.transform:
            new = _aligned_to(new, new_ds, old_ds)
        change, common, metrics = comparison_metrics(old, new, old_ds.transform)
        summary = {
            "observation_a": {"scene_id": old_meta["scene_id"], "datetime": old_meta["observation_datetime"]},
            "observation_b": {"scene_id": new_meta["scene_id"], "datetime": new_meta["observation_datetime"]},
            "threshold": old_meta["threshold"], "crs": old_ds.crs.to_string(),
            "dimensions": [old_ds.width, old_ds.height], "transform": list(old_ds.transform),
            **metrics,
            "limitations": ["Exploratory NDWI classification; no independent accuracy validation.",
              "Changes are not lake-specific because no validated lake boundary was applied.",
              "Pixels invalid in either observation are unknown and excluded; no cloud-obscured pixel is counted as depletion.",
              "Two observations do not establish drought, flood, or causal environmental explanation."]
        }
        profile=old_ds.profile.copy(); profile.update(count=1,dtype="uint8",nodata=UNKNOWN,compress="deflate")
        with rasterio.open(output_dir/"water-change-mask.tif","w",**profile) as dst: dst.write(change,1)
        for label, value, filename in [("expansion",EXPANSION,"water-expansion.geojson"),("depletion",DEPLETION,"water-depletion.geojson")]:
            feats=[]
            for geom,_ in shapes(change,mask=change==value,transform=old_ds.transform):
                feats.append({"type":"Feature","properties":{"change":label,"threshold":old_meta["threshold"]},
                              "geometry":transform_geom(old_ds.crs,"EPSG:4326",geom)})
            (output_dir/filename).write_text(json.dumps({"type":"FeatureCollection","features":feats}))
        summary["processing_seconds"]=round(time.monotonic()-started,3)
        (output_dir/"historical-comparison.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
        fig, axes=plt.subplots(1,3,figsize=(14,5))
        palette=np.zeros((*old.shape,4),dtype="float32")
        def mask_rgb(m):
            x=np.zeros((*m.shape,4),dtype="float32"); x[m==0]=[.62,.56,.42,1];x[m==1]=[.05,.35,.9,1];x[m==255]=[.7,.7,.7,1];return x
        axes[0].imshow(mask_rgb(old));axes[0].set_title("Observation A (older)")
        axes[1].imshow(mask_rgb(new));axes[1].set_title("Observation B (newer)")
        palette[change==0]=[.62,.56,.42,1];palette[change==1]=[.05,.35,.9,1];palette[change==2]=[.1,.75,.25,1];palette[change==3]=[.9,.15,.15,1];palette[change==255]=[.7,.7,.7,1]
        axes[2].imshow(palette);axes[2].set_title("Common-area changes")
        for ax in axes: ax.axis("off")
        from matplotlib.patches import Patch
        fig.legend(handles=[Patch(color=c,label=l) for c,l in [([.62,.56,.42],"Non-water"),([.05,.35,.9],"Water"),([.1,.75,.25],"Expansion"),([.9,.15,.15],"Depletion"),([.7,.7,.7],"Unknown")]],loc="lower center",ncol=5)
        fig.tight_layout(rect=[0,.12,1,1]);fig.savefig(output_dir/"water-comparison.png",dpi=140);plt.close(fig)
        return summary
    finally:
        old_ds.close();new_ds.close()


if __name__ == "__main__":
    print(json.dumps(compare(),indent=2))
