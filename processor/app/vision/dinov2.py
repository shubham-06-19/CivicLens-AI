"""Shared CPU-only, pinned and offline visual feature extraction."""
import os
import threading
from app.vision.inference_guard import inference_slot
import numpy as np
from PIL import Image

MODEL_ID = "facebook/dinov2-small"
MODEL_REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
MODEL_LICENSE = "Apache-2.0"
_encoder = None
_lock = threading.Lock()

def get_encoder():
    global _encoder
    if os.getenv("CIVICLENS_DINO_ENABLED", "false").lower() != "true":
        return None
    with _lock:
        if _encoder is None:
            _encoder = DINOv2Encoder()
        return _encoder

class DINOv2Encoder:
    """CPU only, pinned and offline. Instantiate only when the local model cache is configured."""
    def __init__(self):
        from app.vision.checkpoint import verify_dino
        verify_dino()
        import torch
        from transformers import AutoImageProcessor, AutoModel
        torch.set_num_threads(1)
        self.torch = torch
        self.preprocessor = AutoImageProcessor.from_pretrained(MODEL_ID, revision=MODEL_REVISION, local_files_only=True, trust_remote_code=False)
        self.model = AutoModel.from_pretrained(MODEL_ID, revision=MODEL_REVISION, local_files_only=True, trust_remote_code=False, use_safetensors=True).to("cpu").eval()

    def embed(self, image: Image.Image) -> np.ndarray:
        inputs = self.preprocessor(images=image, return_tensors="pt")
        with inference_slot(), self.torch.inference_mode():
            vector = self.model(**inputs).last_hidden_state[:, 0, :]
            return self.torch.nn.functional.normalize(vector, p=2, dim=1)[0].cpu().numpy()
