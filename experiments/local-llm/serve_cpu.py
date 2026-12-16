"""Loopback-only evaluation bridge for a pinned GGUF using llama.cpp on CPU."""
import argparse
import hashlib
import hmac
import json
import os
import resource
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MODEL = "qwen2.5:1.5b-civiclens"
SHA256 = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
MAX_BODY = 16384


def verify(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != SHA256:
        raise ValueError("GGUF checksum mismatch")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    token = os.getenv("CIVICLENS_LLM_SERVICE_TOKEN", "")
    if args.host != "127.0.0.1" and len(token) < 32:
        parser.error("A service token is required for non-loopback binding")
    try:
        from inference_guard import inference_slot
    except ImportError:
        if os.getenv("CIVICLENS_INFERENCE_LOCK"):
            raise
        from contextlib import nullcontext as inference_slot
    verify(args.model)
    from llama_cpp import Llama

    started = time.perf_counter()
    with inference_slot():
        model = Llama(model_path=str(args.model), n_ctx=2048, n_gpu_layers=0,
                      n_threads=min(4, os.cpu_count() or 1), verbose=False)
    print(json.dumps({"ready": True, "model": MODEL, "digest": SHA256,
                      "initialization_seconds": time.perf_counter() - started}), flush=True)
    slot = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, status, data):
            body = json.dumps(data, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def authorized(self):
            return not token or hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + token)

        def do_GET(self):
            if not self.authorized():
                self.reply(401, {})
                return
            if self.path != "/api/tags":
                self.reply(404, {})
                return
            self.reply(200, {"models": [{"name": MODEL, "digest": SHA256}]})

        def do_POST(self):
            if not self.authorized():
                self.reply(401, {})
                return
            if self.path != "/api/generate":
                self.reply(404, {})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY:
                    raise ValueError()
                data = json.loads(self.rfile.read(length))
                prompt = data["prompt"]
                if data["model"] != MODEL or not isinstance(prompt, str) or len(prompt) > 8192:
                    raise ValueError()
            except (ValueError, KeyError, TypeError):
                self.reply(400, {"error": "Invalid request"})
                return
            if not slot.acquire(blocking=False):
                self.reply(503, {"error": "Model busy"})
                return
            try:
                start = time.perf_counter()
                first = None
                pieces = []
                with inference_slot():
                    stream = model.create_chat_completion(
                    messages=[{"role": "user", "content": prompt}], temperature=0,
                    max_tokens=128, stream=True, response_format={"type": "json_object"})
                    for chunk in stream:
                        part = chunk["choices"][0]["delta"].get("content") or ""
                        if part:
                            if first is None:
                                first = time.perf_counter()
                            pieces.append(part)
                response = "".join(pieces)
                end = time.perf_counter()
                tokens = len(model.tokenize(response.encode(), add_bos=False))
                rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                self.reply(200, {"response": response, "done": True, "metrics": {
                    "first_token_seconds": None if first is None else first - start,
                    "total_seconds": end - start, "output_tokens": tokens,
                    "tokens_per_second_after_first": None if first is None or end <= first else tokens / (end - first),
                    "peak_rss_mib": rss / (1024**2 if os.uname().sysname == "Darwin" else 1024)}})
            except Exception:
                self.reply(500, {"error": "Local inference failed"})
            finally:
                slot.release()

    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
