"""Fetch pinned public model files into ignored local locations when absent."""
import hashlib
from pathlib import Path
from huggingface_hub import hf_hub_download, snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError

ROOT = Path(__file__).resolve().parents[2]
OWL_SHA = "4dbe0399f0b7d7c8dddf1535a98769cc30743bebc877aea681998c8d984ce52b"
QWEN_SHA = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"


def verify(path, expected):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise SystemExit("Model checksum mismatch")


def main():
    owl = ROOT / "models/visual/owlvit-base-patch32"
    if not (owl / "model.safetensors").is_file():
        snapshot_download("google/owlvit-base-patch32", revision="cbc355fb364588351c5d51c7f74465e8e7ec6f72",
                          local_dir=owl, allow_patterns=["*.json", "*.txt", "model.safetensors"])
    verify(owl / "model.safetensors", OWL_SHA)
    llm = ROOT / "models/llm/qwen2.5-1.5b-instruct-q4_k_m.gguf"
    if not llm.is_file():
        hf_hub_download("Qwen/Qwen2.5-1.5B-Instruct-GGUF",
                        "qwen2.5-1.5b-instruct-q4_k_m.gguf",
                        revision="91cad51170dc346986eccefdc2dd33a9da36ead9", local_dir=llm.parent)
    verify(llm, QWEN_SHA)
    cache = ROOT / "experiments/vision/output/benchmark/hf-cache/hub"
    options = dict(revision="ed25f3a31f01632728cabb09d1542f84ab7b0056",
                   cache_dir=cache, allow_patterns=["*.json", "model.safetensors"])
    try:
        snapshot_download("facebook/dinov2-small", local_files_only=True, **options)
    except LocalEntryNotFoundError:
        snapshot_download("facebook/dinov2-small", **options)
    print("Pinned model files available")


if __name__ == "__main__":
    main()
