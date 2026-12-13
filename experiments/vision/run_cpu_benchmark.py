#!/usr/bin/env python3
"""Run the bounded DINOv2 and duplicate-detection PoC on the existing sample."""
from __future__ import annotations

import gc
import hashlib
import json
import os
import resource
import statistics
import time
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments/vision/output/benchmark"
OUT.mkdir(parents=True, exist_ok=True)
os.environ["HF_HOME"] = str(OUT / "hf-cache")
os.environ["TRANSFORMERS_CACHE"] = str(OUT / "hf-cache" / "hub")

import imagehash
import numpy as np
import torch
from huggingface_hub import snapshot_download
from PIL import Image, ImageEnhance

from visual_inference import (
    DINOv2CPUEncoder, MODEL_ID, MODEL_REVISION, exact_duplicate_groups,
    cosine_similarity_matrix, hamming_hex, phash_file, sha256_file,
)


MANIFEST = ROOT / "experiments/vision/output/roads/acquisition-manifest.json"


def peak_rss_mb() -> float:
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports bytes, Linux reports KiB.
    return value / (1024 * 1024) if os.uname().sysname == "Darwin" else value / 1024


def variants(source: Path, directory: Path) -> list[dict]:
    directory.mkdir(parents=True, exist_ok=True)
    made = []
    with Image.open(source) as original:
        rgb = original.convert("RGB")
        resized = rgb.resize((max(32, rgb.width // 2), max(32, rgb.height // 2)), Image.Resampling.LANCZOS)
        p = directory / "controlled-resize.jpg"
        resized.save(p, quality=88)
        made.append({"path": p, "transformation": "resize to half dimensions"})
        p = directory / "controlled-recompressed.jpg"
        rgb.save(p, quality=35)
        made.append({"path": p, "transformation": "JPEG recompression quality 35"})
        p = directory / "controlled-brightness.jpg"
        ImageEnhance.Brightness(rgb).enhance(1.25).save(p, quality=90)
        made.append({"path": p, "transformation": "brightness multiplier 1.25"})
        left, top = int(rgb.width * .08), int(rgb.height * .08)
        right, bottom = int(rgb.width * .92), int(rgb.height * .92)
        p = directory / "controlled-crop.jpg"
        rgb.crop((left, top, right, bottom)).save(p, quality=90)
        made.append({"path": p, "transformation": "central 84% crop"})
    return made


def main() -> None:
    started = time.monotonic()
    source_manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    records = source_manifest["images"]
    paths = [ROOT / row["local_path"] for row in records]
    if len(paths) != 20 or not all(path.is_file() for path in paths):
        raise RuntimeError("Expected the 20 already-acquired Mapillary files")

    downloaded_at = time.monotonic()
    snapshot = Path(snapshot_download(repo_id=MODEL_ID, revision=MODEL_REVISION))
    model_download_seconds = time.monotonic() - downloaded_at
    model_files = [p for p in snapshot.rglob("*") if p.is_file() and ".cache" not in p.parts]
    model_size = sum(p.stat().st_size for p in model_files)
    selected_weight = next((p for p in model_files if p.name == "model.safetensors"), None)
    weight_digest = hashlib.sha256(selected_weight.read_bytes()).hexdigest() if selected_weight else None

    init_start = time.monotonic()
    encoder = DINOv2CPUEncoder()
    initialization_seconds = time.monotonic() - init_start
    latencies = []
    embeddings = []
    failed = []
    for index, path in enumerate(paths):
        t0 = time.perf_counter()
        try:
            vector = encoder.embed(path)
            latency = time.perf_counter() - t0
            latencies.append(latency)
            embeddings.append(vector)
        except Exception as exc:  # retain per-image outcome for benchmark reporting
            failed.append({"image_id": records[index]["image_id"], "error_type": type(exc).__name__})
    if failed or len(embeddings) != len(paths):
        raise RuntimeError("Inference failures: {}".format(json.dumps(failed)))
    vectors = np.stack(embeddings).astype(np.float32)
    norms = np.linalg.norm(vectors, axis=1)
    similarity = cosine_similarity_matrix(vectors)
    np.save(OUT / "embeddings.npy", vectors)
    np.save(OUT / "similarity-matrix.npy", similarity.astype(np.float32))
    nearest = []
    for i, row in enumerate(records):
        order = np.argsort(-similarity[i])
        order = [int(j) for j in order if int(j) != i][:3]
        nearest.append({"image_id": row["image_id"], "neighbors": [
            {"image_id": records[j]["image_id"], "cosine_similarity": float(similarity[i, j])}
            for j in order
        ]})
    (OUT / "nearest-neighbors.json").write_text(json.dumps(nearest, indent=2, allow_nan=False) + "\n")

    hashes = [{"image_id": row["image_id"], "sha256": sha256_file(path),
               "phash64": phash_file(path), "path": str(path.relative_to(ROOT))}
              for row, path in zip(records, paths)]
    exact = exact_duplicate_groups(paths)
    pairwise = []
    for a, b in combinations(hashes, 2):
        distance = hamming_hex(a["phash64"], b["phash64"])
        if distance <= 10:
            pairwise.append({"first_image_id": a["image_id"], "second_image_id": b["image_id"],
                             "hamming_distance": distance, "review_flag_threshold": 10})
    variant_records = []
    variant_dir = OUT / "controlled-test-variants"
    source = paths[0]
    source_hash, source_phash = sha256_file(source), phash_file(source)
    for item in variants(source, variant_dir):
        path = item["path"]
        variant_records.append({
            "transformation": item["transformation"],
            "sha256_equals_source": sha256_file(path) == source_hash,
            "phash64": phash_file(path),
            "phash_hamming_distance": hamming_hex(source_phash, phash_file(path)),
            "flagged_at_distance_10": hamming_hex(source_phash, phash_file(path)) <= 10,
        })
    (OUT / "duplicate-analysis.json").write_text(json.dumps({
        "method": "SHA-256 exact bytes plus 64-bit ImageHash pHash; pHash threshold 10 is a review flag only",
        "original_images": hashes, "exact_duplicate_groups": exact,
        "perceptual_pairs_at_or_below_threshold": pairwise,
        "controlled_test_variants_not_source_evidence": variant_records,
    }, indent=2, allow_nan=False) + "\n")

    # Render a compact labeled similarity matrix with Pillow (no plotting stack).
    from PIL import ImageDraw, ImageFont
    matrix = np.clip((similarity - similarity.min()) / max(float(similarity.max() - similarity.min()), 1e-12), 0, 1)
    pixels = np.zeros((matrix.shape[0], matrix.shape[1], 3), dtype=np.uint8)
    pixels[..., 0] = (45 + 190 * matrix).astype(np.uint8)
    pixels[..., 1] = (30 + 170 * matrix).astype(np.uint8)
    pixels[..., 2] = (110 + 120 * (1.0 - matrix)).astype(np.uint8)
    scale, margin = 24, 95
    preview = Image.fromarray(pixels, "RGB").resize((len(paths) * scale, len(paths) * scale), Image.Resampling.NEAREST)
    canvas = Image.new("RGB", (margin + preview.width + 10, margin + preview.height + 10), "white")
    canvas.paste(preview, (margin, margin))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    draw.text((margin, 12), "DINOv2-S/14 cosine similarity | Mapillary sample (20 images)", fill="black", font=font)
    for i in range(len(paths)):
        draw.text((5, margin + i * scale + 7), str(i), fill="black", font=font)
        draw.text((margin + i * scale + 7, margin - 15), str(i), fill="black", font=font)
    canvas.save(OUT / "similarity-preview.png")

    # Re-load exclusively from the local snapshot, with HF's offline-only flag.
    del encoder
    gc.collect()
    os.environ["HF_HUB_OFFLINE"] = "1"
    offline_start = time.monotonic()
    offline_encoder = DINOv2CPUEncoder(local_files_only=True)
    offline_vector = offline_encoder.embed(paths[0])
    offline_seconds = time.monotonic() - offline_start
    offline_ok = offline_vector.shape == (vectors.shape[1],) and np.isfinite(offline_vector).all()
    del offline_encoder

    sorted_latencies = sorted(latencies)
    p95 = float(np.percentile(sorted_latencies, 95))
    report = {
        "task_id": "CL-D01-004C", "status": "COMPLETED", "platform": "macOS ARM64",
        "python": "3.9.6", "device": "CPU", "gpu_or_mps_used": False,
        "environment": ".venv-vision", "dependencies": {
            "torch": torch.__version__, "transformers": __import__("transformers").__version__,
            "Pillow": __import__("PIL").__version__, "ImageHash": imagehash.__version__,
            "numpy": np.__version__,
        },
        "input_manifest": str(MANIFEST.relative_to(ROOT)), "input_image_count": len(paths),
        "model": {"id": MODEL_ID, "revision": MODEL_REVISION, "license": "Apache-2.0",
                  "snapshot_file_count": len(model_files), "repository_snapshot_bytes": model_size,
                  "loaded_weights_file": "model.safetensors",
                  "loaded_weights_bytes": selected_weight.stat().st_size if selected_weight else None,
                  "loaded_weights_sha256": weight_digest,
                  "download_duration": "not separately measured; model snapshot fetch completed before the successful benchmark rerun",
                  "snapshot_resolution_seconds_on_benchmark_rerun": round(model_download_seconds, 3),
                  "note": "The repository snapshot contains both safetensors and PyTorch serializations of the same checkpoint; Transformers loaded safetensors.",
                  "model_files": [{"name": p.name, "bytes": p.stat().st_size} for p in model_files]},
        "preprocessing": "AutoImageProcessor loaded from the pinned official model repository revision",
        "embedding": {"dimensions": int(vectors.shape[1]), "dtype": str(vectors.dtype),
                      "l2_normalized": bool(np.allclose(norms, 1.0, atol=1e-5)),
                      "successful_inferences": len(embeddings), "failed_inferences": len(failed)},
        "timings_seconds": {"model_initialization": round(initialization_seconds, 3),
                            "first_inference": round(latencies[0], 3),
                            "warm_median": round(float(statistics.median(latencies[1:])), 3),
                            "median_all": round(float(statistics.median(latencies)), 3),
                            "p95_all": round(p95, 3), "offline_local_load_and_one_inference": round(offline_seconds, 3),
                            "total": round(time.monotonic() - started, 3)},
        "peak_process_rss_mb": round(peak_rss_mb(), 1),
        "offline_inference": {"passed": bool(offline_ok), "used_local_files_only": True,
                              "HF_HUB_OFFLINE": True, "embedding_dimensions": int(offline_vector.shape[0])},
        "duplicates": {"exact_groups": len(exact), "unique_original_hashes": len({x["sha256"] for x in hashes}),
                       "perceptual_pairs_flagged_threshold_10": len(pairwise),
                       "controlled_variants": len(variant_records), "variant_results": variant_records},
        "limitations": ["Embeddings measure general visual similarity, not pothole or civic-class detection.",
                        "pHash threshold is an exploratory review flag; it can miss crops or flag similar scenes.",
                        "The Mapillary inputs are provider thumbnails under CC BY-SA 4.0; attribution remains required.",
                        "Single host run; timings and RSS are environment-specific, not production SLOs."],
        "outputs": {name: str(OUT / name) for name in ["vision-benchmark.json", "embeddings.npy",
                     "similarity-matrix.npy", "nearest-neighbors.json", "duplicate-analysis.json",
                     "similarity-preview.png"]},
    }
    (OUT / "vision-benchmark.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps({k: report[k] for k in ["model", "embedding", "timings_seconds", "peak_process_rss_mb",
                                           "offline_inference", "duplicates", "outputs"]}, indent=2))


if __name__ == "__main__":
    main()
