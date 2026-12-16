"""Serialize CPU model loading and inference across services sharing the artifact volume."""
from contextlib import contextmanager
import fcntl
import os
import time


@contextmanager
def inference_slot(timeout=45):
    path = os.getenv("CIVICLENS_INFERENCE_LOCK")
    if not path:
        yield
        return
    fd = os.open(path, os.O_CREAT | os.O_RDONLY, 0o660)
    try:
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("CPU inference slot unavailable") from None
                time.sleep(0.1)
        yield
    finally:
        os.close(fd)
