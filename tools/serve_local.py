"""High-concurrency local static server for iPad / Tailscale Serve direct preview.

Uses a large TCP listen backlog (request_queue_size=256) and HTTP/1.1 keep-alive
so Tailscale Serve's HTTP/2 reverse proxy never hits 502 Bad Gateway during
parallel ES-module + GLB/texture bursts from iPad Safari.
"""
import mimetypes
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765

mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("application/javascript", ".js")


class HighConcurrencyHTTPServer(ThreadingHTTPServer):
    request_queue_size = 256
    allow_reuse_address = True
    daemon_threads = True


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            self.close_connection = True

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    server = HighConcurrencyHTTPServer(("127.0.0.1", PORT), Handler)
    server.serve_forever()
