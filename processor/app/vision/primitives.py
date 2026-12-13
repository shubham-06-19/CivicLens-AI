import hashlib
from pathlib import Path
from PIL import Image

def validate_image(path):
    p=Path(path)
    if not p.is_file(): raise ValueError("image is missing")
    try:
        with Image.open(p) as im: im.verify()
    except Exception: raise ValueError("image is corrupt or unsupported") from None

def sha256(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def phash(path):
    import imagehash
    with Image.open(path) as im: return str(imagehash.phash(im.convert("RGB")))

def phash_distance(first,second): return bin(int(first,16)^int(second,16)).count("1")

class EmbeddingProvider:
    """Lazy interface; concrete model loads only on explicit first use."""
    def embed(self, image_path): raise NotImplementedError
