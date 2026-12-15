"""Local validation of a licensed facility-only image. No model downloads."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import time
from PIL import Image, ImageEnhance
import imagehash

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "processor"))
from app.domains.education.vision import OfflineEncoder, analyze


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if os.getenv("HF_HUB_OFFLINE") != "1" or os.getenv("TRANSFORMERS_OFFLINE") != "1":
        raise SystemExit("Set HF_HUB_OFFLINE=1 and TRANSFORMERS_OFFLINE=1")
    data = args.image.read_bytes()
    start = time.monotonic()
    encoder = OfflineEncoder()
    init_seconds = time.monotonic() - start
    start = time.monotonic()
    result = analyze(data, encoder)
    inference_seconds = time.monotonic() - start
    with Image.open(io.BytesIO(data)) as im:
        original_hash = imagehash.phash(im.convert("RGB"))
        variant = io.BytesIO()
        ImageEnhance.Brightness(im.convert("RGB").resize((480, 360))).enhance(1.05).save(variant, "JPEG", quality=85)
    variant_data = variant.getvalue()
    with Image.open(io.BytesIO(variant_data)) as im:
        distance = int(original_hash - imagehash.phash(im))
    result.pop("embedding")
    result.update({"source_sha256": hashlib.sha256(data).hexdigest(), "model_init_seconds": round(init_seconds,4),
                   "analysis_seconds": round(inference_seconds,4), "embedding_dimensions": 384,
                   "controlled_variant": {"description": "resized, brightened and JPEG recompressed copy",
                       "sha256": hashlib.sha256(variant_data).hexdigest(), "phash_distance": distance}})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
