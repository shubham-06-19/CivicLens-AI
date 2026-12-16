"""Exploratory spatial support diagnostics for existing EOS-04 classifications."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import rasterize, shapes
from rasterio.transform import Affine
from shapely.geometry import shape


def spatial_support(classes: np.ndarray, minimum_pixels: int = 9) -> tuple[np.ndarray, dict]:
    """Flag four-connected new candidates without changing the source classification."""
    if classes.ndim != 2 or minimum_pixels < 1:
        raise ValueError("A 2-D class raster and positive component size are required")
    candidate = classes == 3
    supported = []
    component_count = 0
    for geometry, _ in shapes(candidate.astype("uint8"), mask=candidate, connectivity=4,
                              transform=Affine.identity()):
        component_count += 1
        # Identity transform expresses polygon area in square pixels.
        if shape(geometry).area >= minimum_pixels:
            supported.append((geometry, 1))
    coherent = rasterize(supported, out_shape=classes.shape, transform=Affine.identity(),
                         fill=0, dtype="uint8").astype(bool) if supported else np.zeros(classes.shape, bool)
    result = np.full(classes.shape, 255, dtype="uint8")
    result[np.isin(classes, [1, 2, 3, 4, 5, 6])] = 0
    result[candidate & ~coherent] = 1
    result[coherent] = 2
    return result, {"minimum_component_pixels": minimum_pixels, "connectivity": 4,
                    "candidate_components": component_count, "supported_components": len(supported),
                    "candidate_pixels": int(candidate.sum()), "supported_pixels": int(coherent.sum()),
                    "isolated_candidate_pixels": int((candidate & ~coherent).sum()),
                    "persistent_low_backscatter_pixels": int((classes == 2).sum()),
                    "unresolved_transition_pixels": int(np.isin(classes, [5, 6]).sum()),
                    "status": "EXPLORATORY_ONLY",
                    "limitation": "Spatial coherence is a diagnostic, not confirmation of inundation or permanent water."}


def write_diagnostics(directory: Path, metadata: dict) -> dict:
    with rasterio.open(directory / "flood-classification.tif") as src:
        classes, profile = src.read(1), src.profile.copy()
    mask, diagnostics = spatial_support(classes)
    transform = profile["transform"]
    area = abs(transform.a * transform.e - transform.b * transform.d)
    diagnostics["pixel_area_m2"] = area
    diagnostics["supported_candidate_area_m2"] = diagnostics["supported_pixels"] * area
    diagnostics["isolated_candidate_area_m2"] = diagnostics["isolated_candidate_pixels"] * area
    diagnostics["geometry_screen"] = metadata.get("input_validation", {}).get("local_incidence_angle", {})
    diagnostics["reference_validation"] = "NOT_EXECUTED"
    diagnostics["forecast_status"] = "NOT_IMPLEMENTED"
    profile.update(dtype="uint8", nodata=255, count=1, compress="deflate")
    with rasterio.open(directory / "spatial-support-mask.tif", "w", **profile) as dst:
        dst.write(mask, 1)
        dst.update_tags(class_0="other comparable", class_1="isolated candidate",
                        class_2="spatially supported candidate", class_255="unknown or outside AOI")
    (directory / "spatial-support.json").write_text(json.dumps(diagnostics, indent=2, allow_nan=False) + "\n")
    return diagnostics
