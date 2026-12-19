"""Run the verified local demo loader in the frontend network namespace."""
import importlib.util
import json
from pathlib import Path
import select
import socket
import socketserver
import sys
import threading


class Proxy(socketserver.BaseRequestHandler):
    def handle(self):
        # Preserve the HTTP Host header and the configured public OIDC issuer.
        with socket.create_connection(("keycloak", 8080), timeout=15) as upstream:
            peers = (self.request, upstream)
            while True:
                ready, _, _ = select.select(peers, [], [], 60)
                if not ready:
                    return
                for source in ready:
                    data = source.recv(65536)
                    if not data:
                        return
                    (upstream if source is self.request else self.request).sendall(data)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    credentials = json.loads(Path("/run/civiclens/bootstrap/config.json").read_text())
    spec = importlib.util.spec_from_file_location("release_demo", "/opt/civiclens/scripts/release/load-demo.py")
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)
    # The loader normally reads a local .env. Supply the same values in memory.
    demo.read_env = lambda _: credentials
    sys.argv = ["load-demo", "--env-file", "/dev/null", "--app-url", "http://localhost:5173",
                "--issuer", "http://localhost:8180/realms/civiclens", "--state", "/demo/state.json",
                "--input-root", "/demo/inputs", "--download-inputs"]
    with Server(("127.0.0.1", 8180), Proxy) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            demo.main()
        finally:
            server.shutdown()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Optional demo failed (" + type(exc).__name__ + ").", file=sys.stderr)
        sys.exit(1)
