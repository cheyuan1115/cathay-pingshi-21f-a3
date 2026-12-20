"""High-concurrency local static + live RTX 4070 Cycles Path-Tracing server for iPad / Tailscale Serve.

- Static files: large TCP listen backlog (256) + HTTP/1.1 keep-alive (zero 502 under HTTP/2 bursts).
- POST /api/render4070: invokes Blender 4.2 Cycles OptiX on NVIDIA RTX 4070 using pre-built
  tools/cycles_studio/studio_master.blend and returns a photorealistic AgX JPEG matching the user's
  exact camera angle, Option 10/11 style, and 5 active Nordic furniture pieces!
"""
import gzip
import json
import mimetypes
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VAULT_DIR = ROOT.parent / "3D_Asset_Vault"
STUDIO_LAYOUTS_FILE = VAULT_DIR / "studio_layouts.json"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
BLENDER = Path(r"C:\antigravity\blender\blender-4.2.23-windows-x64\blender.exe")
STUDIO_BLEND = ROOT / "tools" / "cycles_studio" / "studio_master.blend"
RENDER_SCRIPT = ROOT / "tools" / "render_cycles_4070.py"
RENDER_LOCK = threading.Lock()

mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("model/gltf+json", ".gltf")
mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("image/vnd.radiance", ".hdr")


class HighConcurrencyHTTPServer(ThreadingHTTPServer):
    request_queue_size = 256
    allow_reuse_address = True
    daemon_threads = True


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def translate_path(self, path):
        clean = urllib.parse.unquote(path.split("?", 1)[0].split("#", 1)[0])
        if clean == "/vault" or clean.startswith("/vault/"):
            rel = clean[len("/vault"):].lstrip("/")
            base = VAULT_DIR.resolve()
            target = (base / rel).resolve() if rel else base
            try:
                target.relative_to(base)
            except ValueError:
                return str(base)
            return str(target)
        return super().translate_path(path)

    def do_GET(self):
        path_only = self.path.split("?", 1)[0]
        if path_only == "/vault":
            self.send_response(301)
            self.send_header("Location", "/vault/")
            self.end_headers()
            return
        if path_only in ("/studio", "/studio/"):
            self.send_response(302)
            self.send_header("Location", "/?style=italian_luxury&cam=flex9&studio=1")
            self.end_headers()
            return
        if path_only == "/api/vault/lite":
            cat_file = VAULT_DIR / "catalog.json"
            if cat_file.exists():
                try:
                    raw_list = json.loads(cat_file.read_text(encoding="utf-8"))
                    lite = [
                        {
                            "id": x.get("id"), "category_folder": x.get("category_folder"),
                            "category_zh": x.get("category_zh"), "subcategory_zh": x.get("subcategory_zh", ""), "brand": x.get("brand"),
                            "name": x.get("name"), "score": x.get("score", 0),
                            "size_kb": x.get("size_kb", 0), "downloaded_file": x.get("downloaded_file", ""),
                            "rel_model": x.get("rel_model", ""), "rel_thumb": x.get("rel_thumb", ""),
                            "tags": (x.get("tags") or [])[:5],
                        }
                        for x in raw_list
                        if x.get("category_folder") != "13_Textures_4K材質庫"
                        and str(x.get("downloaded_file", "")).lower().endswith((".glb", ".gltf"))
                    ]
                    self._send_bytes(200, "application/json; charset=utf-8", json.dumps(lite, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
                    return
                except Exception as exc:
                    self._send_bytes(500, "text/plain; charset=utf-8", str(exc).encode("utf-8"))
                    return
            self._send_bytes(200, "application/json; charset=utf-8", b"[]")
            return
        if path_only == "/api/studio/layouts":
            if STUDIO_LAYOUTS_FILE.exists():
                raw = STUDIO_LAYOUTS_FILE.read_bytes()
            else:
                raw = b"{\"layouts\":{}}"
            self._send_bytes(200, "application/json; charset=utf-8", raw)
            return
        super().do_GET()

    def end_headers(self):
        p = self.path.split("?", 1)[0].lower()
        if p.endswith((".glb", ".gltf", ".bin", ".blend", ".jpg", ".jpeg", ".png", ".webp", ".wasm", ".hdr")):
            self.send_header("Cache-Control", "public, max-age=86400")
        else:
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        super().end_headers()

    def setup(self):
        super().setup()
        try:
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4 * 1024 * 1024)
        except OSError:
            pass

    def copyfile(self, source, outputfile):
        shutil.copyfileobj(source, outputfile, length=1024 * 1024)

    def _send_bytes(self, status, content_type, data, allow_gzip=True):
        ae = self.headers.get("Accept-Encoding", "")
        if allow_gzip and "gzip" in ae and len(data) > 2048 and any(t in content_type for t in ("json", "text/", "javascript", "css")):
            data = gzip.compress(data, compresslevel=5)
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        path_only = self.path.split("?", 1)[0]
        if path_only == "/api/vault/lite":
            cat_file = VAULT_DIR / "catalog.json"
            if cat_file.exists():
                try:
                    raw_list = json.loads(cat_file.read_text(encoding="utf-8"))
                    lite = [
                        {
                            "id": x.get("id"), "category_folder": x.get("category_folder"),
                            "category_zh": x.get("category_zh"), "subcategory_zh": x.get("subcategory_zh", ""), "brand": x.get("brand"),
                            "name": x.get("name"), "score": x.get("score", 0),
                            "size_kb": x.get("size_kb", 0), "downloaded_file": x.get("downloaded_file", ""),
                            "rel_model": x.get("rel_model", ""), "rel_thumb": x.get("rel_thumb", ""),
                            "tags": (x.get("tags") or [])[:5],
                        }
                        for x in raw_list
                        if x.get("category_folder") != "13_Textures_4K材質庫"
                        and str(x.get("downloaded_file", "")).lower().endswith((".glb", ".gltf"))
                    ]
                    self._send_bytes(200, "application/json; charset=utf-8", json.dumps(lite, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
                    return
                except Exception as exc:
                    self._send_bytes(500, "text/plain; charset=utf-8", str(exc).encode("utf-8"))
                    return
            self._send_bytes(200, "application/json; charset=utf-8", b"[]")
            return
        if path_only == "/api/studio/layouts":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length) if length > 0 else b"{}"
                data = json.loads(raw.decode("utf-8"))
                VAULT_DIR.mkdir(parents=True, exist_ok=True)
                STUDIO_LAYOUTS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                self._send_bytes(200, "application/json; charset=utf-8", b"{\"ok\":true}")
            except Exception as exc:
                self._send_bytes(400, "text/plain; charset=utf-8", f"Invalid JSON: {exc}".encode("utf-8"))
            return
        if path_only != "/api/render4070":
            self._send_bytes(404, "text/plain; charset=utf-8", b"Not Found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            job = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            self._send_bytes(400, "text/plain; charset=utf-8", f"Invalid JSON: {exc}".encode("utf-8"))
            return

        if not BLENDER.exists() or not STUDIO_BLEND.exists():
            self._send_bytes(503, "text/plain; charset=utf-8", b"RTX 4070 studio scene not initialized yet")
            return

        with RENDER_LOCK:
            with tempfile.TemporaryDirectory(prefix="rt4070_") as td:
                job_file = Path(td) / "job.json"
                out_file = Path(td) / "render.jpg"
                job_file.write_text(json.dumps(job), encoding="utf-8")
                proc = subprocess.run(
                    [
                        str(BLENDER),
                        "--background",
                        str(STUDIO_BLEND),
                        "--python",
                        str(RENDER_SCRIPT),
                        "--",
                        str(job_file),
                        str(out_file),
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    timeout=180,
                )
                if proc.returncode != 0 or not out_file.exists():
                    tail = proc.stdout[-600:].decode("utf-8", errors="ignore")
                    self._send_bytes(500, "text/plain; charset=utf-8", f"Blender error:\n{tail}".encode("utf-8"))
                    return
                jpg = out_file.read_bytes()
        self._send_bytes(200, "image/jpeg", jpg)

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            self.close_connection = True

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    server = HighConcurrencyHTTPServer(("0.0.0.0", PORT), Handler)
    server.serve_forever()
