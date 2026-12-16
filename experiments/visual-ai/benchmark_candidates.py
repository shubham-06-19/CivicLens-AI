"""Bounded offline candidate benchmark. Input images stay local; no ground truth is inferred."""
import argparse
import hashlib
import json
import os
import resource
import statistics
import sys
import time
from pathlib import Path

from app.vision.civic_candidates import MODEL_ID, REVISION, WEIGHTS_SHA256, _get_detector, suggest
from app.domains.roads.analysis import image_quality
from app.domains.nutrition.vision import inspect_image, quality
from app.domains.sanitation.vision import analyze as sanitation_quality
from app.domains.education.vision import analyze as education_quality


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="append", required=True, help="domain=local-image-path")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if len(args.sample) > 20:
        parser.error("At most 20 samples are allowed")
    directory = os.environ.get("CIVICLENS_OWL_MODEL_DIR")
    if not directory:
        parser.error("CIVICLENS_OWL_MODEL_DIR must point to the pinned local snapshot")
    start = time.perf_counter()
    detector = _get_detector(directory)
    initialization = time.perf_counter() - start
    rows = []
    for sample in args.sample:
        domain, path = sample.split("=", 1)
        data = Path(path).read_bytes()
        if domain == "roads":
            screening = image_quality(data)
        elif domain == "nutrition":
            screening = quality(inspect_image(data)[0])
        elif domain == "sanitation":
            screening = sanitation_quality(data)["quality"]
        elif domain == "education":
            screening = education_quality(data)["quality"]
        else:
            parser.error("Unknown domain")
        start = time.perf_counter()
        result = suggest(data, domain, screening["status"], detector)
        rows.append({"domain": domain, "sha256": hashlib.sha256(data).hexdigest(),
                     "quality": screening["status"], "status": result["status"],
                     "reason": result["reason"], "candidate_count": len(result["candidates"]),
                     "candidates": result["candidates"],
                     "seconds": time.perf_counter() - start})
    times = sorted(r["seconds"] for r in rows if r["reason"] != "image_quality")
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    report = {"model_id": MODEL_ID, "revision": REVISION, "weights_sha256": WEIGHTS_SHA256,
              "initialization_seconds": initialization, "peak_rss_mib": rss / (1024**2 if sys.platform == "darwin" else 1024),
              "first_inference_seconds": rows[0]["seconds"] if rows else None,
              "median_seconds": statistics.median(times) if times else None,
              "p95_seconds": times[max(0, int((len(times) * .95 + .999999)) - 1)] if times else None,
              "samples": rows, "accuracy": "NOT_EVALUATED_NO_VERIFIED_BOX_LABELS"}
    Path(args.output).write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
