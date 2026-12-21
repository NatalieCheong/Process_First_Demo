"""A small web server for the showcase. Standard library only.

    python -m process_first.server
"""
from __future__ import annotations

import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .service import StateError, System, reset

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("PROCESS_FIRST_DATA_DIR", ROOT / "data"))
LOCK = threading.Lock()


class Handler(SimpleHTTPRequestHandler):
    def _json(self, payload, status=200):
        body = json.dumps(payload, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/status":
            with LOCK:
                return self._json(System(DATA).status())
        if self.path.startswith("/api/"):
            return self._json({"error": "not found"}, 404)
        return super().do_GET()

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 10_000:
            return self._json({"error": "request too large"}, 413)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json({"error": "invalid JSON"}, 400)
        with LOCK:
            try:
                if self.path == "/api/reset":
                    return self._json(reset(DATA).status())
                system = System(DATA)
                routes = {"/api/run": system.run, "/api/ask": lambda: system.ask(body.get("question")),
                          "/api/repair": lambda: system.repair(str(body.get("finding"))),
                          "/api/away": lambda: system.set_away(body.get("away"))}
                if self.path in routes:
                    return self._json(routes[self.path]())
            except StateError as exc:
                return self._json({"error": str(exc)}, 409)
        return self._json({"error": "not found"}, 404)

    def log_message(self, *args):
        pass


def main():
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(ROOT / "docs")))
    print(f"Process First showcase: http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
