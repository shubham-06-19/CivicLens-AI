"""Exploratory spectral change, not a construction detector."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from rasterio.features import shapes
from rasterio.warp import transform_geom, transform

from app.geospatial.primitives import pixel_area

STABLE, CHANGED, BUILT_UP, UNKNOWN, OUTSIDE = 0, 1, 2, 255, 254
THRESHOLDS = (0.05, 0.10, 0.15, 0.20)


def indices(bands, masks, inside):
    if not all(bands[k].shape == inside.shape == masks[k].shape for k in ("red", "nir", "swir16", "scl")):
        raise ValueError("Bands and masks must share a grid")
    red, nir, swir = (bands[k] for k in ("red", "nir", "swir16"))
    valid = inside & np.isin(bands["scl"], [4, 5, 6])
    for k in ("red", "nir", "swir16", "scl"):
        valid &= masks[k] & np.isfinite(bands[k])
    valid &= (red >= 0) & (nir >= 0) & (swir >= 0)
    valid &= (swir + nir > 1e-7) & (nir + red > 1e-7)
    ndbi = np.full(inside.shape, np.nan, np.float32)
    ndvi = np.full(inside.shape, np.nan, np.float32)
    np.divide(swir - nir, swir + nir, out=ndbi, where=valid)
    np.divide(nir - red, nir + red, out=ndvi, where=valid)
    return ndbi, ndvi, valid


def classify(a, b, inside, threshold):
    if not np.isfinite(threshold) or not 0 < threshold <= 1:
        raise ValueError("Threshold must be finite and in (0, 1]")
    n0, v0, ok0 = a
    n1, v1, ok1 = b
    if not all(x.shape == inside.shape for x in (n0, v0, ok0, n1, v1, ok1)):
        raise ValueError("Observations must share the analysis grid")
    common = inside & ok0 & ok1 & np.isfinite(n0) & np.isfinite(v0) & np.isfinite(n1) & np.isfinite(v1)
    delta_n, delta_v = n1 - n0, v1 - v0
    changed = common & ((np.abs(delta_n) >= threshold) | (np.abs(delta_v) >= threshold))
    candidate = changed & (delta_n >= threshold) & (n1 > 0) & (delta_v <= -threshold / 2)
    result = np.full(inside.shape, OUTSIDE, np.uint8)
    result[inside] = UNKNOWN
    result[common] = STABLE
    result[changed] = CHANGED
    result[candidate] = BUILT_UP
    return result, common, delta_n


def candidate_coherence(classes):
    """Count local support without treating isolated spectral changes as verified construction."""
    candidates = classes == BUILT_UP
    padded = np.pad(candidates.astype(np.uint8), 1)
    height, width = candidates.shape
    neighbors = sum(padded[y:y + height, x:x + width].astype(np.uint16)
                    for y in range(3) for x in range(3))
    supported = candidates & (neighbors >= 3)
    return {"window_pixels": 9, "minimum_candidate_neighbors_including_center": 3,
            "supported_pixels": int(supported.sum()), "isolated_or_weak_pixels": int((candidates & ~supported).sum()),
            "status": "EXPLORATORY_ONLY", "interpretation": "Local spectral coherence does not verify construction."}


def summarize(classes, inside, area):
    if area <= 0 or not np.isfinite(area):
        raise ValueError("Projected pixel area must be positive")
    counts = {name: int(np.count_nonzero(classes == value)) for name, value in
              (("stable", STABLE), ("changed", CHANGED), ("built_up_candidate", BUILT_UP),
               ("unknown", UNKNOWN), ("outside", OUTSIDE))}
    total = int(inside.sum())
    if sum(counts[k] for k in ("stable", "changed", "built_up_candidate", "unknown")) != total:
        raise ArithmeticError("AOI classification counts do not reconcile")
    if np.any((classes == OUTSIDE) != ~inside):
        raise ArithmeticError("Outside-AOI pixels must remain excluded")
    valid = total - counts["unknown"]
    return {"counts": counts, "inside_pixels": total, "valid_pixels": valid,
            "common_valid_coverage_percent": 100 * valid / total if total else 0,
            "pixel_area_m2": area, "areas_m2": {k: v * area for k, v in counts.items() if k != "outside"}}


def _json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def _raster(path, data, profile, nodata):
    with rasterio.open(path, "w", driver="GTiff", **profile, count=1, dtype=data.dtype,
                       nodata=nodata, compress="deflate") as dst:
        dst.write(data, 1)


def _features(classes, profile):
    features = []
    selected = np.isin(classes, [CHANGED, BUILT_UP])
    for geom, value in shapes(classes, mask=selected, transform=profile["transform"]):
        geometry = transform_geom(profile["crs"], "EPSG:4326", geom, precision=8)
        features.append({"type": "Feature", "geometry": geometry,
                         "properties": {"class": "built_up_candidate" if value == BUILT_UP else "spectral_change"}})
    return {"type": "FeatureCollection", "features": features}


def _preview(a, b, classes, path):
    def index_image(values):
        valid = np.isfinite(values)
        t = np.clip((np.nan_to_num(values) + 0.5) / 1.0, 0, 1)
        rgb = np.stack((t * 230, (1 - t) * 180, (1 - t) * 220), axis=-1).astype(np.uint8)
        rgb[~valid] = (90, 90, 90)
        return Image.fromarray(rgb)
    colors = np.zeros((*classes.shape, 3), dtype=np.uint8)
    palette = {STABLE: (80, 150, 110), CHANGED: (240, 170, 65), BUILT_UP: (210, 65, 55),
               UNKNOWN: (110, 110, 110), OUTSIDE: (235, 235, 235)}
    for k, color in palette.items():
        colors[classes == k] = color
    panels = [index_image(a[0]), index_image(b[0]), Image.fromarray(colors)]
    w, h = panels[0].size
    canvas = Image.new("RGB", (max(600, w * 3), h + 72), "white")
    draw = ImageDraw.Draw(canvas)
    for i, (panel, title) in enumerate(zip(panels, ["Baseline NDBI", "Later NDBI", "Change classes"])):
        canvas.paste(panel, (i * w, 24))
        draw.text((i * w + 4, 5), title, fill="black")
    draw.text((5, h + 30), "Green: stable  Orange: spectral change  Red: built-up candidate", fill="black")
    draw.text((5, h + 46), "Gray: unknown  Light gray: outside AOI", fill="black")
    canvas.save(path)


def _map_layers(a, b, classes, profile, out):
    for name, values in (("baseline-ndbi", a[0]), ("event-ndbi", b[0])):
        valid = np.isfinite(values)
        t = np.clip((np.nan_to_num(values) + 0.5), 0, 1)
        rgba = np.stack((230*t, 180*(1-t), 220*(1-t), valid*255), axis=-1).astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(out / (name + ".png"))
    palette = np.zeros((*classes.shape, 4), dtype=np.uint8)
    for k, color in ((STABLE, (80, 150, 110, 190)), (CHANGED, (240, 170, 65, 230)),
                     (BUILT_UP, (210, 65, 55, 255)), (UNKNOWN, (110, 110, 110, 180))):
        palette[classes == k] = color
    Image.fromarray(palette, "RGBA").save(out / "change-overlay.png")
    t = profile["transform"]
    w, h = profile["width"], profile["height"]
    corners = [t * p for p in ((0, 0), (w, 0), (w, h), (0, h))]
    xs, ys = transform(profile["crs"], "EPSG:4326", [p[0] for p in corners], [p[1] for p in corners])
    return [[x, y] for x, y in zip(xs, ys)]


def analyze(first, second, profile, inside, scenes, output, threshold=0.10):
    if not profile["crs"].is_projected or profile["crs"].linear_units not in ("metre", "meter"):
        raise ValueError("Analysis requires a projected metre grid")
    if not inside.any():
        raise ValueError("AOI has no pixels on the reference grid")
    a, b = indices(*first, inside), indices(*second, inside)
    classes, common, delta = classify(a, b, inside, threshold)
    if not common.any():
        raise ValueError("No common valid observations")
    area = pixel_area(profile["transform"], profile["crs"])
    summary = summarize(classes, inside, area)
    sensitivity = []
    for t in THRESHOLDS:
        c, _, _ = classify(a, b, inside, t)
        union = int(((c == BUILT_UP) | (classes == BUILT_UP)).sum())
        sensitivity.append({"threshold": t, **summarize(c, inside, area)["areas_m2"],
                            "candidate_jaccard_with_selected": float(((c == BUILT_UP) & (classes == BUILT_UP)).sum() / union) if union else None})
    result = {"status": "EXPLORATORY_ONLY", "algorithm_id": "sentinel2-ndbi-ndvi-change",
              "algorithm_version": "1.1.0", "scenes": scenes, "threshold": threshold,
              "grid": {"crs": str(profile["crs"]), "width": profile["width"], "height": profile["height"],
                       "resolution_m": [abs(profile["transform"].a), abs(profile["transform"].e)],
                       "transform": list(profile["transform"])[:6]},
              **summary, "sensitivity": sensitivity, "candidate_coherence": candidate_coherence(classes),
              "quality": {"baseline_valid_pixels": int((inside & a[2]).sum()),
                          "event_valid_pixels": int((inside & b[2]).sum()),
                          "common_valid_pixels": int(common.sum()),
                          "unknown_inside_pixels": int((inside & ~common).sum()),
                          "accepted_scl_classes": [4, 5, 6],
                          "index_out_of_range_pixels": int((common & ((abs(delta) > 2) | (abs(a[0]) > 1) | (abs(b[0]) > 1) | (abs(a[1]) > 1) | (abs(b[1]) > 1))).sum())},
              "limitations": ["NDBI and NDVI changes are exploratory spectral indicators, not verified construction.",
                              "Bare soil, seasonal vegetation, moisture and illumination can produce similar signals.",
                              "No completion, expenditure, legality or structural quality is inferred.",
                              "Only common valid pixels are compared; no extrapolation to unknown areas."],
              "method": "NDBI=(B11-B08)/(B11+B08); NDVI=(B08-B04)/(B08+B04). "
                        "Changed when absolute index difference >= threshold. Built-up candidate additionally "
                        "requires NDBI increase >= threshold, later NDBI > 0 and NDVI decrease >= threshold/2. "
                        "SCL 4,5,6 only; nonfinite, negative reflectance and invalid denominators excluded."}
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    _raster(out / "change-mask.tif", classes, profile, UNKNOWN)
    _raster(out / "ndbi-change.tif", np.where(common, delta, -9999).astype("float32"), profile, -9999)
    _json(out / "change.geojson", _features(classes, profile))
    result["image_corners_wgs84"] = _map_layers(a, b, classes, profile, out)
    _json(out / "analysis.json", result)
    _preview(a, b, classes, out / "comparison.png")
    return result
