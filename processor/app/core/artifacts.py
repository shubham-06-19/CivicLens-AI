from __future__ import annotations
import hashlib, os, re, tempfile
from pathlib import Path, PurePosixPath
from .errors import ProcessorError
from .models import ArtifactRef

class LocalArtifactStore:
    """Scoped, root-confined local store. Never accepts an absolute/client filesystem path."""
    def __init__(self, root: str | Path, max_bytes: int = 512 * 1024 * 1024):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.max_bytes = max_bytes

    def _resolve(self, key: str) -> Path:
        p = PurePosixPath(key)
        if p.is_absolute() or not p.parts or any(x in ("", ".", "..") for x in p.parts) or "\\" in key:
            raise ProcessorError("ARTIFACT_PATH_INVALID", "Artifact key is invalid")
        target = (self.root / Path(*p.parts)).resolve()
        if not target.is_relative_to(self.root):
            raise ProcessorError("ARTIFACT_PATH_INVALID", "Artifact key is outside storage root")
        return target

    def put(self, key: str, data: bytes, media_type: str, artifact_id: str) -> ArtifactRef:
        if len(data) > self.max_bytes:
            raise ProcessorError("ARTIFACT_TOO_LARGE", "Artifact exceeds configured size limit")
        target = self._resolve(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".upload-", dir=str(target.parent))
        try:
            # Backend and processor share a private group on the Compose volume.
            # Preserve data confidentiality from other container users while allowing
            # the backend to validate and stream processor outputs.
            os.fchmod(fd, 0o640)
            with os.fdopen(fd, "wb") as f:
                f.write(data); f.flush(); os.fsync(f.fileno())
            os.replace(tmp_name, target)
        except Exception:
            try: os.unlink(tmp_name)
            except OSError: pass
            raise
        digest = hashlib.sha256(data).hexdigest()
        return ArtifactRef(artifact_id=artifact_id, key=key, sha256=digest, media_type=media_type, byte_size=len(data))

    def read(self, ref: ArtifactRef) -> bytes:
        path = self._resolve(ref.key)
        try: data = path.read_bytes()
        except OSError: raise ProcessorError("ARTIFACT_NOT_FOUND", "Input artifact is unavailable") from None
        if len(data) != ref.byte_size or hashlib.sha256(data).hexdigest() != ref.sha256:
            raise ProcessorError("ARTIFACT_INTEGRITY_FAILED", "Input artifact integrity check failed")
        return data
