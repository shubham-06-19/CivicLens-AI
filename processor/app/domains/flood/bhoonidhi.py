"""Credential-safe adapter for refreshing the approved May 22 baseline.

No credentials or provider response bodies are logged. Acquisition delegates to
the existing member-range, calibration, and alignment implementation.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path


def acquire_approved_baseline() -> dict:
    experiments = Path(os.environ.get("FLOOD_EXPERIMENTS_DIR", "experiments/satellite")).resolve()
    if not (experiments / "bhoonidhi_client.py").is_file():
        raise RuntimeError("Bhoonidhi client code is unavailable")
    if str(experiments) not in sys.path:
        sys.path.insert(0, str(experiments))
    if not os.environ.get("BHOONIDHI_USERNAME") or not os.environ.get("BHOONIDHI_PASSWORD"):
        raise RuntimeError("BHOONIDHI_USERNAME and BHOONIDHI_PASSWORD are required in the processor environment")
    assessment = Path(os.environ.get("FLOOD_GEOMETRY_ASSESSMENT", str(experiments / "output/flood/geometry-assessment.json"))).resolve()
    output = Path(os.environ.get("FLOOD_RASTER_DIR", str(experiments / "output/flood/rasters"))).resolve()
    if not assessment.is_file() or not output.is_dir():
        raise RuntimeError("approved geometry assessment or acquired event rasters are unavailable")
    path = experiments / "flood_baseline_replacement.py"
    spec = importlib.util.spec_from_file_location("civiclens_flood_baseline_replacement", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Flood baseline acquisition adapter could not be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ASSESSMENT = assessment
    module.OUTPUT_DIR = output
    # The existing implementation emits safe identifiers and metrics only; do not
    # propagate or log HTTP request/response bodies from the provider.
    result = module.acquire()
    return {key: value for key, value in result.items() if key not in ("access_token", "credentials")}
