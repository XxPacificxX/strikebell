"""The local web server: static dashboard files and a small JSON API."""
import json
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import config
from .actions import POSTS
from .sources import WatchError
from .storage import history, state

WEB = Path(__file__).resolve().parent / "web"
PAGES = {"/": ("index.html", "text/html"), "/app.css": ("app.css", "text/css"),
         "/app.js": ("app.js", "text/javascript"), "/icon.svg": ("icon.svg", "image/svg+xml"),
         "/mark.svg": ("mark.svg", "image/svg+xml"), "/mark-on-dark.svg": ("mark-on-dark.svg", "image/svg+xml")}


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        # Keeps other websites open in the browser from reaching this app.
        if self.headers.get("Host") in (f"localhost:{config.PORT}", f"127.0.0.1:{config.PORT}"):
            return True
        self.send(403, {"error": "Forbidden"})
        return False

    def do_GET(self):
        if not self.allowed():
            return
        url = urlsplit(self.path)
        if url.path in PAGES:
            name, ctype = PAGES[url.path]
            self.send(200, (WEB / name).read_bytes(), ctype)
        elif url.path == "/api/state":
            self.send(200, state())
        elif url.path == "/api/history":
            q = parse_qs(url.query)
            try:
                self.send(200, history(int(q["id"][0]), int(q["days"][0])))
            except (KeyError, ValueError):
                self.send(400, {"error": "Bad request"})
        else:
            self.send(404, {"error": "Not found"})

    def do_POST(self):
        if not self.allowed():
            return
        action = POSTS.get(self.path)
        if not action or self.headers.get_content_type() != "application/json":
            return self.send(400, {"error": "Bad request"})
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 100_000)))
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self.send(400, {"error": "Bad request"})
        try:
            self.send(200, action(body))
        except WatchError as e:
            self.send(422, {"error": str(e)})
        except Exception:
            traceback.print_exc()
            self.send(500, {"error": "Something went wrong. See the app's console window."})

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # on Windows, reuse would let two copies share the port
    daemon_threads = True
