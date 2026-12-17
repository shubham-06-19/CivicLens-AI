"""Require the locally verified DINOv2 weights before invoking Transformers."""
from hashlib import file_digest
from pathlib import Path


def verify_dino():
    from huggingface_hub import hf_hub_download
    from app.vision.dinov2 import MODEL_ID, MODEL_REVISION

    path = hf_hub_download(MODEL_ID, "model.safetensors", revision=MODEL_REVISION, local_files_only=True)
    with Path(path).open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1":
            raise RuntimeError("Unrecognized DINOv2 checkpoint")
