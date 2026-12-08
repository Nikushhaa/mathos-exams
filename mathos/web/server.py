"""The website: a WSGI application around the same ``ui/`` and ``Api`` as the desktop app.

    GET  /                 the app (signed in) — otherwise a redirect to /login
    GET  /login            sign in / register page (ui/web/login.html)
    GET  /<file>           static files from ui/
    POST /auth/register    {email, password}             → sets the session cookie
    POST /auth/login       {email, password}             → sets the session cookie
    POST /auth/logout
    POST /auth/password    {old, new}                    → other sessions are signed out
    GET  /auth/me
    POST /api/<endpoint>   {args: [...]}                 → the signed-in user's Api (same envelope as the desktop)
    GET  /healthz

Security: the session cookie is HttpOnly + SameSite=Lax (+ Secure behind HTTPS); every POST must be JSON and, when the
browser sends an Origin header, come from this site; responses carry a strict Content-Security-Policy and no-sniff /
no-frame headers; request bodies are limited; static paths cannot leave ``ui/``. Serve it behind a TLS proxy
(Caddy / nginx) in production — see docs/WEB.md.
"""

from __future__ import annotations

import json
import logging
import mimetypes
import threading
from dataclasses import dataclass, field
from email.utils import formatdate, parsedate_to_datetime
from http import HTTPStatus
from http.cookies import SimpleCookie
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import urlsplit

from mathos import __version__
from mathos.api import endpoint_names
from mathos.app import ContentBundle
from mathos.core.clock import Clock
from mathos.core.errors import MathOSError
from mathos.core.paths import AppPaths, resource_root
from mathos.web.accounts import SESSION_DAYS, AccountStore, AuthError
from mathos.web.users import UserApps
from mathos.web.webapi import WebApi

log = logging.getLogger("mathos.web")

COOKIE = "mathos_session"
MAX_BODY = 8 * 1024 * 1024            # a student's own copy of a literary work may be a few MB
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "font-src 'self' data:; connect-src 'self'; media-src 'self' data: blob:; object-src 'none'; frame-ancestors 'none'; "
       "base-uri 'self'; form-action 'self'")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("image/svg+xml", ".svg")

StartResponse = Callable[..., Any]


@dataclass
class WebConfig:
    data_dir: Path
    resources: Path = field(default_factory=resource_root)
    secure_cookies: bool = False          # True behind HTTPS
    trust_proxy: bool = False             # take the client IP from X-Forwarded-For (only behind your own proxy)
    registration_open: bool = True
    max_open_users: int = 200


class Response:
    def __init__(self, status: int, body: bytes = b"", content_type: str = "text/plain; charset=utf-8",
                 headers: list[tuple[str, str]] | None = None) -> None:
        self.status, self.body, self.headers = status, body, list(headers or [])
        if content_type:
            self.headers.append(("Content-Type", content_type))

    @classmethod
    def json(cls, data: Any, status: int = 200) -> "Response":
        return cls(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8",
                   [("Cache-Control", "no-store")])

    @classmethod
    def redirect(cls, location: str) -> "Response":
        return cls(302, b"", "", [("Location", location), ("Cache-Control", "no-store")])


def _error(code: str, message_ka: str, status: int = 400) -> Response:
    return Response.json({"ok": False, "error": {"code": code, "message_ka": message_ka}}, status)


class WebServer:
    def __init__(self, config: WebConfig, *, clock: Clock | None = None, bundle: ContentBundle | None = None) -> None:
        self.config = config
        config.data_dir.mkdir(parents=True, exist_ok=True)
        self.clock = clock or Clock()
        self.accounts = AccountStore(config.data_dir / "accounts.db", self.clock)
        self.bundle = bundle or ContentBundle.load(AppPaths(resources=config.resources, user_data=config.data_dir))
        self.users = UserApps(config.data_dir, config.resources, self.bundle, clock=clock, max_open=config.max_open_users)
        self.ui_dir = (config.resources / "ui").resolve()
        self.endpoints = frozenset(endpoint_names())
        self._purge_lock = threading.Lock()
        log.info("MathOS web %s ready; data: %s", __version__, config.data_dir)

    def close(self) -> None:
        self.users.close_all()
        self.accounts.close()

    # ------------------------------------------------------------ WSGI
    def __call__(self, environ: dict[str, Any], start_response: StartResponse) -> Iterable[bytes]:
        try:
            resp = self.handle(environ)
        except Exception:  # pragma: no cover - last resort
            log.exception("web request failed: %s %s", environ.get("REQUEST_METHOD"), environ.get("PATH_INFO"))
            resp = _error("server", "სერვერზე შეცდომა მოხდა. სცადე თავიდან.", 500)
        headers = resp.headers + [("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"),
                                  ("Referrer-Policy", "same-origin"), ("Content-Security-Policy", CSP),
                                  ("Content-Length", str(len(resp.body)))]
        if self.config.secure_cookies:
            headers.append(("Strict-Transport-Security", "max-age=31536000"))
        start_response(f"{resp.status} {HTTPStatus(resp.status).phrase}", headers)
        return [resp.body] if environ.get("REQUEST_METHOD") != "HEAD" else [b""]

    # ------------------------------------------------------------ helpers
    def _client_ip(self, environ: dict[str, Any]) -> str:
        if self.config.trust_proxy and environ.get("HTTP_X_FORWARDED_FOR"):
            return environ["HTTP_X_FORWARDED_FOR"].split(",")[0].strip()
        return environ.get("REMOTE_ADDR", "")

    def _token(self, environ: dict[str, Any]) -> str | None:
        raw = environ.get("HTTP_COOKIE")
        if not raw:
            return None
        try:
            c = SimpleCookie(raw)
        except Exception:
            return None
        return c[COOKIE].value if COOKIE in c else None

    def _session_cookie(self, token: str, max_age: int) -> tuple[str, str]:
        parts = [f"{COOKIE}={token}", "Path=/", "HttpOnly", "SameSite=Lax", f"Max-Age={max_age}"]
        if self.config.secure_cookies:
            parts.append("Secure")
        return ("Set-Cookie", "; ".join(parts))

    def _same_origin(self, environ: dict[str, Any]) -> bool:
        origin = environ.get("HTTP_ORIGIN")
        if not origin:
            return True                                  # old browsers / tools: the JSON content type still blocks forms
        host = environ.get("HTTP_X_FORWARDED_HOST") if self.config.trust_proxy and environ.get("HTTP_X_FORWARDED_HOST") \
            else environ.get("HTTP_HOST", "")
        return urlsplit(origin).netloc.lower() == host.lower()

    def _json_body(self, environ: dict[str, Any]) -> Any:
        if not environ.get("CONTENT_TYPE", "").lower().startswith("application/json"):
            raise ValueError("json required")
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            raise ValueError("bad length") from None
        if length > MAX_BODY:
            raise OverflowError
        raw = environ["wsgi.input"].read(length) if length else b""
        return json.loads(raw or b"{}")

    def _user(self, environ: dict[str, Any]) -> dict[str, Any] | None:
        return self.accounts.user_for_token(self._token(environ))

    # ------------------------------------------------------------ routing
    def handle(self, environ: dict[str, Any]) -> Response:
        method = environ.get("REQUEST_METHOD", "GET")
        path = environ.get("PATH_INFO", "/") or "/"
        if method == "POST":
            if not self._same_origin(environ):
                return _error("origin", "მოთხოვნა სხვა საიტიდან მოვიდა.", 403)
            try:
                body = self._json_body(environ)
            except OverflowError:
                return _error("too_large", "მონაცემები ძალიან დიდია.", 413)
            except ValueError:
                return _error("bad_request", "მოთხოვნა არასწორია.", 400)
            if path.startswith("/api/"):
                return self.api(environ, path[5:], body)
            if path.startswith("/auth/"):
                return self.auth(environ, path[6:], body)
            return _error("not_found", "ვერ მოიძებნა.", 404)
        if method not in ("GET", "HEAD"):
            return Response(405, b"method not allowed", headers=[("Allow", "GET, HEAD, POST")])
        if path == "/healthz":
            return Response(200, b"ok", headers=[("Cache-Control", "no-store")])
        if path == "/auth/me":
            user = self._user(environ)
            return Response.json({"ok": True, "data": AccountStore.public(user) if user else None})
        if path in ("/login", "/login.html", "/web/login.html"):
            if self._user(environ):
                return Response.redirect("/")
            return self.static(environ, "web/login.html", no_store=True)
        if path in ("/", "/index.html"):
            if not self._user(environ):
                return Response.redirect("/login")
            return self.static(environ, "index.html", no_store=True)
        return self.static(environ, path.lstrip("/"))

    # ------------------------------------------------------------ /auth
    def auth(self, environ: dict[str, Any], action: str, body: Any) -> Response:
        body = body if isinstance(body, dict) else {}
        ip = self._client_ip(environ)
        try:
            if action == "register":
                if not self.config.registration_open:
                    raise AuthError("closed", message_ka="რეგისტრაცია დროებით დახურულია.")
                user = self.accounts.register(body.get("email"), body.get("password"), ip)
                log.info("registered user %s", user["id"])
                return self._signed_in(environ, user)
            if action == "login":
                user = self.accounts.authenticate(body.get("email"), body.get("password"), ip)
                return self._signed_in(environ, user)
            if action == "logout":
                self.accounts.delete_session(self._token(environ))
                resp = Response.json({"ok": True, "data": None})
                resp.headers.append(self._session_cookie("", 0))
                return resp
            if action == "password":
                user = self._user(environ)
                if not user:
                    return _error("auth", "შესვლა საჭიროა.", 401)
                self.accounts.change_password(user["id"], body.get("old"), body.get("new"))
                self.accounts.delete_sessions(user["id"], keep=self._token(environ))
                return Response.json({"ok": True, "data": None})
        except AuthError as e:
            return Response.json({"ok": False, "error": {"code": e.code, "message_ka": e.message_ka}},
                                 429 if "rate" in str(e) else 400)
        return _error("not_found", "ვერ მოიძებნა.", 404)

    def _signed_in(self, environ: dict[str, Any], user: dict[str, Any]) -> Response:
        token = self.accounts.create_session(user["id"], environ.get("HTTP_USER_AGENT", ""))
        resp = Response.json({"ok": True, "data": AccountStore.public(user)})
        resp.headers.append(self._session_cookie(token, SESSION_DAYS * 86400))
        if self._purge_lock.acquire(blocking=False):
            try:
                self.accounts.purge_expired()
            finally:
                self._purge_lock.release()
        return resp

    # ------------------------------------------------------------ /api
    def api(self, environ: dict[str, Any], name: str, body: Any) -> Response:
        user = self._user(environ)
        if not user:
            return _error("auth", "სესია დასრულდა — შედი თავიდან.", 401)
        if name not in self.endpoints:
            return _error("not_found", "უცნობი მოთხოვნა.", 404)
        args = body.get("args", []) if isinstance(body, dict) else None
        if not isinstance(args, list):
            return _error("bad_request", "მოთხოვნა არასწორია.", 400)
        entry = self.users.get(user["id"])
        with entry.lock:
            api = WebApi(entry.app, AccountStore.public(user))
            try:
                result = getattr(api, name)(*args)
            except MathOSError as e:                     # _endpoint already wraps these; belt and braces
                result = {"ok": False, "error": {"code": e.code, "message_ka": e.message_ka}}
        return Response.json(result)

    # ------------------------------------------------------------ static files
    def static(self, environ: dict[str, Any], rel: str, *, no_store: bool = False) -> Response:
        try:
            target = (self.ui_dir / rel).resolve()
        except (OSError, ValueError):
            return Response(404, b"not found")
        if not target.is_relative_to(self.ui_dir) or not target.is_file():
            return Response(404, b"not found")
        stat = target.stat()
        last_mod = formatdate(stat.st_mtime, usegmt=True)
        headers = [("Last-Modified", last_mod), ("Cache-Control", "no-store" if no_store else "no-cache")]
        since = environ.get("HTTP_IF_MODIFIED_SINCE")
        if since and not no_store:
            try:
                if int(parsedate_to_datetime(since).timestamp()) >= int(stat.st_mtime):
                    return Response(304, b"", "", headers)
            except (TypeError, ValueError):
                pass
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/json", "image/svg+xml"):
            ctype += "; charset=utf-8"
        return Response(200, target.read_bytes(), ctype, headers)


def make_app(data_dir: Path, **kwargs: Any) -> WebServer:
    return WebServer(WebConfig(data_dir=Path(data_dir), **kwargs))
