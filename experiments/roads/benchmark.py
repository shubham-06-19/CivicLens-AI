"""Run Roads review analysis on a local attributed Mapillary cache. No downloads."""
from __future__ import annotations

import argparse
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "processor"))
sys.path.insert(0, str(ROOT / "experiments" / "vision"))
from app.domains.roads.acquisition import read_cache
from app.domains.roads.analysis import analyze


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "experiments/roads/output/benchmark.json")
    parser.add_argument("--embeddings", action="store_true", help="Use the already cached pinned DINOv2 model")
    args = parser.parse_args()
    geometry = {"type": "Polygon", "coordinates": [[[72.895,19.115],[72.925,19.115],
                [72.925,19.140],[72.895,19.140],[72.895,19.115]]]}
    started = time.monotonic()
    records = read_cache(args.cache, geometry, "2015-01-01", "2022-12-31", 25)
    result = analyze(records)
    result["benchmark"] = {"platform": platform.platform(), "python": platform.python_version(),
                           "image_bytes": sum(len(data) for _,data in records)}
    if args.embeddings:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        import numpy as np
        from visual_inference import DINOv2CPUEncoder, MODEL_ID, MODEL_REVISION, cosine_similarity_matrix
        tick = time.monotonic()
        encoder = DINOv2CPUEncoder(local_files_only=True)
        init = time.monotonic() - tick
        vectors, latencies = [], []
        for entry, _ in records:
            tick = time.monotonic()
            vectors.append(encoder.embed(args.cache / "images" / (entry["image_id"] + ".jpg")))
            latencies.append(time.monotonic() - tick)
        matrix = cosine_similarity_matrix(np.stack(vectors)) if vectors else np.empty((0,0))
        neighbors = []
        for i, (entry, _) in enumerate(records):
            ranked = [j for j in np.argsort(-matrix[i]) if j != i][:3]
            neighbors.append({"image_id": entry["image_id"], "neighbors": [
                {"image_id": records[j][0]["image_id"], "cosine": float(matrix[i,j])} for j in ranked]})
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss_mb = rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024
        result["benchmark"]["embedding"] = {"model": MODEL_ID, "revision": MODEL_REVISION, "license": "Apache-2.0",
            "offline": True, "device": "cpu", "successes": len(vectors), "dimensions": len(vectors[0]) if vectors else 0,
            "initialization_seconds": init, "first_seconds": latencies[0] if latencies else None,
            "warm_median_seconds": float(np.median(latencies[1:])) if len(latencies)>1 else None,
            "p95_seconds": float(np.percentile(latencies,95)) if latencies else None,
            "peak_rss_mb": rss_mb, "nearest_neighbors": neighbors}
    result["benchmark"]["duration_seconds"] = time.monotonic() - started
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"summary": result["summary"], "benchmark": {k:v for k,v in result["benchmark"].items() if k != "embedding"},
                      "embedding": {k:v for k,v in result["benchmark"].get("embedding",{}).items() if k != "nearest_neighbors"}}, indent=2))


if __name__ == "__main__":
    main()
