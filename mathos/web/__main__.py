"""Command line for the website.

    python -m mathos.web serve --data DIR [--host 127.0.0.1] [--port 8000] [--https] [--behind-proxy] [--threads 8]
    python -m mathos.web users --data DIR
    python -m mathos.web admin EMAIL --data DIR [--remove]
    python -m mathos.web ai-key --data DIR          (asks for the Anthropic key; or set MATHOS_AI_KEY)

``MATHOS_WEB_DATA`` may replace ``--data``. Production: run behind Caddy / nginx with HTTPS and pass ``--https
--behind-proxy`` (secure cookies, client IP from X-Forwarded-For). See docs/WEB.md.
"""

from __future__ import annotations

import argparse
import getpass
import logging
import os
import sys
from pathlib import Path

from mathos.core.logging_setup import configure_logging

log = logging.getLogger("mathos.web")


def _data(args: argparse.Namespace) -> Path:
    d = args.data or os.environ.get("MATHOS_WEB_DATA")
    if not d:
        sys.exit("--data DIR is required (or set MATHOS_WEB_DATA)")
    return Path(d).expanduser().resolve()


def serve(args: argparse.Namespace) -> int:
    from mathos.web.server import WebConfig, WebServer

    data = _data(args)
    configure_logging(data / "logs", debug=args.debug)
    app = WebServer(WebConfig(data_dir=data, secure_cookies=args.https, trust_proxy=args.behind_proxy,
                              registration_open=not args.closed))
    if not app.bundle.validation.ok:
        log.error("content has errors — see the log")
    try:
        import waitress  # type: ignore[import-not-found]
    except ImportError:
        waitress = None
    print(f"MathOS web on http://{args.host}:{args.port}  (data: {data})", flush=True)
    try:
        if waitress is not None and not args.dev:
            waitress.serve(app, host=args.host, port=args.port, threads=args.threads, ident="MathOS",
                           max_request_body_size=9 * 1024 * 1024)
        else:
            from socketserver import ThreadingMixIn
            from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

            class _Quiet(WSGIRequestHandler):
                def log_message(self, fmt: str, *a: object) -> None:
                    log.debug("http: " + fmt, *a)

            class _Threaded(ThreadingMixIn, WSGIServer):
                daemon_threads = True

            if waitress is None and not args.dev:
                print("waitress is not installed — using the development server (pip install waitress)", flush=True)
            make_server(args.host, args.port, app, server_class=_Threaded, handler_class=_Quiet).serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.close()
    return 0


def users(args: argparse.Namespace) -> int:
    from mathos.web.accounts import AccountStore

    store = AccountStore(_data(args) / "accounts.db")
    rows = store.users()
    for u in rows:
        flags = " ".join(x for x in ("admin" if u["is_admin"] else "", "disabled" if u["disabled"] else "") if x)
        print(f"{u['id']:>5}  {u['email']:<40} {u['plan']:<5} {u['plan_until'] or '':<11} {u['created_at'][:10]}  {flags}")
    print(f"{len(rows)} users")
    return 0


def admin(args: argparse.Namespace) -> int:
    from mathos.web.accounts import AccountStore

    store = AccountStore(_data(args) / "accounts.db")
    user = store.user_by_email(args.email)
    if not user:
        print(f"no user with e-mail {args.email} — register on the site first")
        return 1
    store.set_admin(user["id"], not args.remove)
    print(f"{user['email']}: admin = {not args.remove}")
    return 0


def ai_key(args: argparse.Namespace) -> int:
    from mathos.services.ai_review import AiError, AiKeyStore

    store = AiKeyStore(_data(args) / "ai.json")
    key = getpass.getpass("Anthropic API key (sk-ant-…): ")
    try:
        st = store.save(key, args.model)
    except AiError as e:
        print(e.message_ka)
        return 1
    print(f"saved: {st['masked']} · model {st['model']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m mathos.web", description="MathOS website")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve", help="run the website")
    s.add_argument("--data")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--threads", type=int, default=8)
    s.add_argument("--https", action="store_true", help="the site is served over HTTPS (secure cookies, HSTS)")
    s.add_argument("--behind-proxy", action="store_true", help="trust X-Forwarded-For / X-Forwarded-Host from your proxy")
    s.add_argument("--closed", action="store_true", help="no new registrations")
    s.add_argument("--dev", action="store_true", help="the simple threaded server (no waitress)")
    s.add_argument("--debug", action="store_true")
    s.set_defaults(func=serve)
    u = sub.add_parser("users", help="list accounts")
    u.add_argument("--data")
    u.set_defaults(func=users)
    a = sub.add_parser("admin", help="make an account an administrator")
    a.add_argument("email")
    a.add_argument("--data")
    a.add_argument("--remove", action="store_true")
    a.set_defaults(func=admin)
    k = sub.add_parser("ai-key", help="store the site's Anthropic API key")
    k.add_argument("--data")
    k.add_argument("--model")
    k.set_defaults(func=ai_key)
    args = p.parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
