#!/usr/bin/env python3
"""Read small Sentinel-2 COG windows and align them to the Green asset grid."""

import json
import time
from pathlib import Path

import numpy as np
import rasterio
from pystac_client import Client
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.warp import reproject
from rasterio.windows import from_bounds, transform as window_transform


INPUT = Path("experiments/satellite/output/catalogue-results.json")
OUTPUT = Path("experiments/satellite/output/rasters")
AOI = [72.895, 19.115, 72.925, 19.140]


def projected_bounds(bbox, src_crs):
    west, south, east, north = bbox
    tx = Transformer.from_crs("EPSG:4326", src_crs, always_xy=True)
    corners = [tx.transform(west, south), tx.transform(west, north), tx.transform(east, south), tx.transform(east, north)]
    xs, ys = zip(*corners)
    return min(xs), min(ys), max(xs), max(ys)


def crop_window(dataset, bbox):
    bounds = projected_bounds(bbox, dataset.crs)
    return from_bounds(*bounds, transform=dataset.transform).round_offsets().round_lengths()


def align_to_reference(source, ref_profile, dst_nodata=None):
    destination = np.full((ref_profile["height"], ref_profile["width"]),
                          dst_nodata if dst_nodata is not None else 0, dtype=source["dtype"])
    reproject(source=source["array"], destination=destination,
              src_transform=source["transform"], src_crs=source["crs"], src_nodata=source["nodata"],
              dst_transform=ref_profile["transform"], dst_crs=ref_profile["crs"], dst_nodata=dst_nodata,
              resampling=Resampling.nearest)
    return destination


def acquire(input_path=INPUT, output_dir=OUTPUT):
    started = time.monotonic()
    catalogue = json.loads(Path(input_path).read_text())
    scene = min(catalogue["scenes"], key=lambda item: item["cloud_cover_percent"])
    client = Client.open(catalogue["endpoint"], timeout=30)
    item = client.get_collection(catalogue["collection"]).get_item(scene["scene_id"])
    asset_keys = {"green": scene["green_asset"], "nir": scene["nir_asset"], "scl": scene["scene_classification_asset"]}
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff"):
        with rasterio.open(item.assets[asset_keys["green"]].href) as green_ds:
            green_window = crop_window(green_ds, AOI).intersection(rasterio.windows.Window(0, 0, green_ds.width, green_ds.height))
            green = green_ds.read(1, window=green_window, masked=False)
            green_profile = green_ds.profile.copy()
            green_profile.update(width=int(green_window.width), height=int(green_window.height),
                                 transform=window_transform(green_window, green_ds.transform), tiled=False)
            metadata = {"scene_id": scene["scene_id"], "datetime": scene["observation_datetime"],
                        "cloud_cover_percent": scene["cloud_cover_percent"], "bbox_wgs84": AOI,
                        "assets": {}, "alignment": "Green grid; NIR bilinear, SCL nearest-neighbour",
                        "note": "Reflectance values remain stored as provided; scale/offset are metadata only and are not applied."}
            arrays = {"green": green}
            sources = {"green": {"array": green, "transform": green_profile["transform"],
                                  "crs": green_profile["crs"], "nodata": green_ds.nodata, "dtype": green.dtype}}
            for name in ("nir", "scl"):
                with rasterio.open(item.assets[asset_keys[name]].href) as ds:
                    win = crop_window(ds, AOI).intersection(rasterio.windows.Window(0, 0, ds.width, ds.height))
                    arr = ds.read(1, window=win, masked=False)
                    src = {"array": arr, "transform": window_transform(win, ds.transform), "crs": ds.crs,
                           "nodata": ds.nodata, "dtype": arr.dtype}
                    method = Resampling.nearest if name == "scl" else Resampling.bilinear
                    dst = np.full(green.shape, ds.nodata if ds.nodata is not None else 0, dtype=arr.dtype)
                    reproject(source=arr, destination=dst, src_transform=src["transform"], src_crs=src["crs"],
                              src_nodata=src["nodata"], dst_transform=green_profile["transform"],
                              dst_crs=green_profile["crs"], dst_nodata=ds.nodata, resampling=method)
                    arrays[name] = dst
                    sources[name] = src
                    metadata["assets"][name] = {"key": asset_keys[name], "href": item.assets[asset_keys[name]].href,
                        "source_crs": str(ds.crs), "source_resolution": list(ds.res), "source_nodata": ds.nodata,
                        "raster_bands": item.assets[asset_keys[name]].extra_fields.get("raster:bands")}
            metadata["assets"]["green"] = {"key": asset_keys["green"], "href": item.assets[asset_keys["green"]].href,
                "source_crs": str(green_ds.crs), "source_resolution": list(green_ds.res), "source_nodata": green_ds.nodata,
                "raster_bands": item.assets[asset_keys["green"]].extra_fields.get("raster:bands")}

    for name, arr in arrays.items():
        profile = green_profile.copy()
        profile.update(count=1, dtype=arr.dtype, nodata=sources[name]["nodata"], compress="deflate")
        with rasterio.open(output_dir / (name + ".tif"), "w", **profile) as dst:
            dst.write(arr, 1)
    metadata["grid"] = {"width": green_profile["width"], "height": green_profile["height"],
                        "crs": str(green_profile["crs"]), "transform": list(green_profile["transform"]),
                        "resolution": list(green_profile["transform"][0:6:4])}
    metadata["execution_seconds"] = round(time.monotonic() - started, 3)
    metadata["output_bytes"] = {p.name: p.stat().st_size for p in output_dir.glob("*.tif")}
    (output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return metadata


if __name__ == "__main__":
    result = acquire()
    print(json.dumps({"scene_id": result["scene_id"], "grid": result["grid"],
                      "execution_seconds": result["execution_seconds"], "output_bytes": result["output_bytes"]}, indent=2))
