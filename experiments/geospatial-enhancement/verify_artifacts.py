"""Verify generated local artifacts without publishing source data."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from shapely.geometry import shape


def reject_constant(value):
    raise ValueError("Non-finite JSON constant: " + value)


def verify(root):
    results = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name == "artifact-checks.json":
            continue
        entry = {"path": str(path.relative_to(root)), "bytes": path.stat().st_size,
                 "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        try:
            if path.suffix in (".json", ".geojson"):
                doc = json.loads(path.read_text(), parse_constant=reject_constant)
                if path.suffix == ".geojson":
                    for feature in doc.get("features", []):
                        geom = shape(feature["geometry"])
                        if geom.is_empty or not geom.is_valid:
                            raise ValueError("Invalid geometry")
                        w, s, e, n = geom.bounds
                        if not (-180 <= w <= e <= 180 and -90 <= s <= n <= 90):
                            raise ValueError("Geometry outside WGS84 bounds")
            elif path.suffix == ".tif":
                with rasterio.open(path) as ds:
                    if not ds.crs or ds.width < 1 or ds.height < 1:
                        raise ValueError("Invalid raster grid")
                    data = ds.read(1, masked=True).compressed()
                    if not np.isfinite(data).all():
                        raise ValueError("Nonfinite valid raster values")
            elif path.suffix == ".png":
                with Image.open(path) as image:
                    image.verify()
            else:
                continue
            entry["status"] = "PASS"
        except Exception as exc:
            entry.update(status="FAIL", error_type=type(exc).__name__, reason=str(exc)[:120])
        results.append(entry)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    results = verify(args.root)
    (args.root / "artifact-checks.json").write_text(json.dumps(results, indent=2) + "\n")
    print("Artifacts:", len(results), "failed:", sum(r["status"] == "FAIL" for r in results))
    if not results or any(r["status"] == "FAIL" for r in results):
        raise SystemExit(1)
