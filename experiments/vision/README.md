# Visual AI feasibility experiments

This directory contains a bounded, CPU-only DINOv2 embedding and duplicate-detection PoC. It is not production application code.

## Reproduce

Use the separate ARM64 macOS Python 3.9.6 environment and pinned dependencies in `requirements-benchmark.txt`. Run `python -m pytest experiments/vision/test_visual_inference.py -q`, then `python -B experiments/vision/run_cpu_benchmark.py`. The runner loads `facebook/dinov2-small` at the immutable revision recorded in the model manifest, uses the official Transformers image processor, and supports CPU-only offline loading. Local images, model cache and generated outputs are ignored by Git.

## Evidence and status

The observed 20-image benchmark, model checksum, Mapillary source/attribution, and limitations are recorded in `evidence/CL-D01-004.md` and manifests under `datasets/manifests/`. CPU embeddings, cosine similarity and offline loading are **VERIFIED**. Exact plus pHash duplicate triage is **VERIFIED_WITH_LIMITATIONS**. Domain classification is **DOMAIN_CLASSIFICATION_NOT_VALIDATED** because the acquired Mapillary sample has no task labels and no licensed labeled road/food evaluation sample was available. Production classifiers and localized detectors are **PRODUCTION_DETECTORS_NOT_IMPLEMENTED**. No production requirement is marked complete.
