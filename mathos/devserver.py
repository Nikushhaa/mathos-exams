"""Development bridge: serves ``ui/`` and the :class:`Api` over localhost HTTP.

Used for UI development in a normal browser (with DevTools) and for automated
UI smoke tests. The desktop build never starts this server.

    POST /api/<endpoint>   body: {"args": [...]}   → the endpoint's JSON envelope
"""

from __future__ import annotations

import json
import threading
import time
import logging
import mimetypes
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from mathos.api import Api, endpoint_names

log = logging.getLogger(__name__)

mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("font/woff2", ".woff2")


class _Handler(SimpleHTTPRequestHandler):
    api: Api
    endpoints: frozenset[str]

    def log_message(self, fmt: str, *args) -> None:  # route to logging, not stderr
        log.debug("devserver: " + fmt, *args)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self) -> None:  # noqa: N802
        if not self.path.startswith("/api/"):
            self.send_error(404)
            return
        name = self.path[len("/api/"):].split("?")[0]
        if name not in self.endpoints:
            self.send_error(404, "unknown endpoint")
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            args = body.get("args", [])
            if not isinstance(args, list):
                raise ValueError("args must be a list")
        except (ValueError, json.JSONDecodeError):
            self.send_error(400, "bad json")
            return
        self.server.last_request = time.monotonic()  # type: ignore[attr-defined]
        result = getattr(self.api, name)(*args)
        payload = json.dumps(result, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def make_server(api: Api, ui_dir: Path, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    handler = partial(type("Handler", (_Handler,), {"api": api, "endpoints": frozenset(endpoint_names())}),
                      directory=str(ui_dir))
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    server.last_request = time.monotonic()  # type: ignore[attr-defined]
    return server


def stop_when_idle(server: ThreadingHTTPServer, idle_seconds: float, poll: float = 30.0) -> threading.Thread:
    """Browser fallback: the page calls the API at least every 30 s while open (heartbeat), so a long
    silence means the tab was closed — shut the server down instead of running invisibly forever."""
    def watch() -> None:
        while True:
            time.sleep(poll)
            if time.monotonic() - server.last_request > idle_seconds:  # type: ignore[attr-defined]
                log.info("No browser activity for %.0f s — stopping", idle_seconds)
                server.shutdown()
                return
    t = threading.Thread(target=watch, daemon=True)
    t.start()
    return t
