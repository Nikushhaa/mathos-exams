"""Stage W1: the website — accounts, sessions, per-user data, security of the HTTP layer, the web Api."""

from __future__ import annotations

import io
import json
import threading

import pytest

from mathos.app import ContentBundle
from mathos.core.paths import AppPaths, resource_root
from mathos.web.accounts import AccountStore, AuthError, hash_password, verify_password
from mathos.web.server import COOKIE, CSP, MAX_BODY, WebConfig, WebServer


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    return ContentBundle.load(AppPaths(resources=resource_root(), user_data=tmp_path_factory.mktemp("b")))


@pytest.fixture
def web(tmp_path, bundle):
    srv = WebServer(WebConfig(data_dir=tmp_path / "site"), bundle=bundle)
    yield srv
    srv.close()


class Client:
    """Calls the WSGI app directly, keeping the session cookie like a browser."""

    def __init__(self, app: WebServer, host: str = "mathos.ge") -> None:
        self.app, self.host, self.cookie = app, host, None

    def req(self, method: str, path: str, body=None, *, origin: str | None = None, ctype: str = "application/json",
            raw: bytes | None = None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else b"")
        env = {"REQUEST_METHOD": method, "PATH_INFO": path, "CONTENT_TYPE": ctype, "CONTENT_LENGTH": str(len(data)),
               "wsgi.input": io.BytesIO(data), "REMOTE_ADDR": "10.0.0.1", "HTTP_HOST": self.host}
        if self.cookie:
            env["HTTP_COOKIE"] = f"{COOKIE}={self.cookie}"
        if origin:
            env["HTTP_ORIGIN"] = origin
        out = {}

        def start(status, headers):
            out["status"], out["headers"] = int(status.split()[0]), headers
        payload = b"".join(self.app(env, start))
        for k, v in out["headers"]:
            if k == "Set-Cookie" and v.startswith(COOKIE + "="):
                self.cookie = v.split(";")[0].split("=", 1)[1] or None
        return out["status"], out["headers"], payload

    def json(self, method, path, body=None, **kw):
        status, headers, payload = self.req(method, path, body, **kw)
        return status, json.loads(payload)

    def api(self, name, *args):
        return self.json("POST", f"/api/{name}", {"args": list(args)})[1]

    def register(self, email="nika@example.ge", password="password123"):
        return self.json("POST", "/auth/register", {"email": email, "password": password})


# ------------------------------------------------------------------ accounts
def test_password_hashing():
    h = hash_password("საიდუმლო-123")
    assert h.startswith("scrypt$") and "საიდუმლო" not in h and h != hash_password("საიდუმლო-123")
    assert verify_password("საიდუმლო-123", h) and not verify_password("საიდუმლო-124", h) and not verify_password("x", "garbage")


def test_register_rules(tmp_path):
    store = AccountStore(tmp_path / "a.db")
    u = store.register(" Nika@Example.GE ", "password123")
    assert u["email"] == "nika@example.ge" and u["plan"] == "free" and not u["is_admin"]
    for email, pw in [("not-an-email", "password123"), ("a@b.ge", "short"), ("NIKA@example.ge", "password123")]:
        with pytest.raises(AuthError):
            store.register(email, pw)
    assert store.authenticate("NIKA@EXAMPLE.GE", "password123")["id"] == u["id"]
    with pytest.raises(AuthError):
        store.authenticate("nika@example.ge", "wrong-password")
    with pytest.raises(AuthError):
        store.authenticate("nobody@example.ge", "password123")


def test_login_rate_limit(tmp_path):
    store = AccountStore(tmp_path / "a.db")
    store.register("nika@example.ge", "password123")
    for _ in range(8):
        with pytest.raises(AuthError):
            store.authenticate("nika@example.ge", "nope-nope", "1.1.1.1")
    with pytest.raises(AuthError) as e:                      # even the right password is refused for a while
        store.authenticate("nika@example.ge", "password123", "1.1.1.1")
    assert e.value.args[0] == "rate"


def test_sessions_are_stored_hashed_and_expire(tmp_path):
    from datetime import timedelta
    from mathos.core.clock import Clock
    clock = Clock()
    store = AccountStore(tmp_path / "a.db", clock)
    u = store.register("nika@example.ge", "password123")
    token = store.create_session(u["id"])
    assert store.user_for_token(token)["id"] == u["id"] and store.user_for_token("x" * 40) is None
    raw = (tmp_path / "a.db").read_bytes()
    assert token.encode() not in raw
    store._x("UPDATE sessions SET expires_at = ?", ((clock.now().replace(tzinfo=None) - timedelta(seconds=1)).isoformat(),))
    assert store.user_for_token(token) is None
    t2 = store.create_session(u["id"])
    store.set_disabled(u["id"], True)
    assert store.user_for_token(t2) is None


# ------------------------------------------------------------------ HTTP
def test_pages_need_a_session(web):
    c = Client(web)
    status, headers, _ = c.req("GET", "/")
    assert status == 302 and dict(headers)["Location"] == "/login"
    status, headers, body = c.req("GET", "/login")
    assert status == 200 and b"auth-form" in body and dict(headers)["Content-Security-Policy"] == CSP
    assert c.json("POST", "/api/app_info", {"args": []}) == (401, {"ok": False, "error": {"code": "auth", "message_ka": "სესია დასრულდა — შედი თავიდან."}})
    status, data = c.register()
    assert status == 200 and data["ok"] and c.cookie
    status, headers, body = c.req("GET", "/")
    assert status == 200 and b"js/app.js" in body
    assert c.req("GET", "/login")[0] == 302


def test_session_cookie_flags(web, bundle, tmp_path):
    status, headers, _ = Client(web).req("POST", "/auth/register", {"email": "a@example.ge", "password": "password123"})
    cookie = dict(headers)["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie and "Secure" not in cookie
    secure = WebServer(WebConfig(data_dir=tmp_path / "s2", secure_cookies=True), bundle=bundle)
    status, headers, _ = Client(secure).req("POST", "/auth/register", {"email": "a@example.ge", "password": "password123"})
    assert "Secure" in dict(headers)["Set-Cookie"] and "Strict-Transport-Security" in dict(headers)
    secure.close()


def test_post_protection(web):
    c = Client(web)
    c.register()
    assert c.req("POST", "/api/app_info", {"args": []}, origin="https://evil.example")[0] == 403
    assert c.req("POST", "/api/app_info", {"args": []}, origin="https://mathos.ge")[0] == 200
    assert c.req("POST", "/api/app_info", raw=b"args=1", ctype="application/x-www-form-urlencoded")[0] == 400
    assert c.req("POST", "/api/app_info", raw=b"{not json")[0] == 400
    status, headers, _ = c.req("POST", "/api/ka_save_text", raw=b"x" * 10, ctype="application/json")
    env_big = {"args": []}
    assert c.req("POST", "/api/app_info", env_big)[0] == 200
    big = Client(web)
    big.cookie = c.cookie
    status, _, _ = big.req("POST", "/api/ka_save_text", raw=b"{}", ctype="application/json")
    assert status == 200
    # a declared length above the limit is refused before reading
    env = {"REQUEST_METHOD": "POST", "PATH_INFO": "/api/app_info", "CONTENT_TYPE": "application/json",
           "CONTENT_LENGTH": str(MAX_BODY + 1), "wsgi.input": io.BytesIO(b""), "HTTP_HOST": "mathos.ge",
           "HTTP_COOKIE": f"{COOKIE}={c.cookie}"}
    got = {}
    web(env, lambda s, h: got.setdefault("s", s))
    assert got["s"].startswith("413")
    assert c.json("POST", "/api/no_such_endpoint", {"args": []})[0] == 404
    assert c.json("POST", "/api/app_info", {"args": "x"})[0] == 400


def test_static_files_stay_inside_ui(web):
    c = Client(web)
    assert c.req("GET", "/js/app.js")[0] == 200
    for path in ("/../mathos/app.py", "/../../etc/passwd", "/%2e%2e/mathos/app.py", "/css/../../pyproject.toml"):
        assert c.req("GET", path)[0] == 404, path
    assert c.req("GET", "/healthz")[2] == b"ok"
    assert c.req("DELETE", "/")[0] == 405


def test_users_are_isolated(web):
    a, b = Client(web), Client(web)
    a.register("a@example.ge")
    b.register("b@example.ge")
    assert a.api("create_profile", "ანა", 10)["ok"]
    assert b.api("get_profile")["data"] is None                  # b sees nothing of a
    assert b.api("create_profile", "ბექა", 5)["ok"]
    assert a.api("get_profile")["data"]["name"] == "ანა" and b.api("get_profile")["data"]["name"] == "ბექა"
    ua, ub = web.accounts.user_by_email("a@example.ge"), web.accounts.user_by_email("b@example.ge")
    assert (web.config.data_dir / "users" / str(ua["id"]) / "mathos.db").exists()
    assert (web.config.data_dir / "users" / str(ub["id"]) / "mathos.db").exists()
    assert web.users.get(ua["id"]).app.content is web.users.get(ub["id"]).app.content     # content loaded once


def test_web_api_differences(web):
    c = Client(web)
    c.register()
    info = c.api("app_info")["data"]
    assert "data_dir" not in info and info["web"] == {"email": "nika@example.ge", "plan": "free", "plan_until": None}
    assert c.api("create_profile", "ნიკა", 10)["ok"]
    exp = c.api("export_progress")["data"]
    assert exp["filename"].endswith(".json") and json.loads(exp["text"])["tables"]["profile"][0]["name"] == "ნიკა"
    assert c.api("ai_save_key", "sk-ant-" + "x" * 30)["error"]["code"] == "not_on_web"
    assert c.api("ai_clear_key")["error"]["code"] == "not_on_web"
    st = c.api("ai_status")["data"]
    assert st["web"] and st["masked"] == "" and not st["configured"]
    assert c.api("list_backups")["data"] == []
    imp = c.api("import_progress", exp["text"])                   # an export can be restored (also into the desktop app)
    assert imp["ok"]


def test_server_ai_key_is_never_shown(web, monkeypatch):
    monkeypatch.setenv("MATHOS_AI_KEY", "sk-ant-" + "s" * 40)
    c = Client(web)
    c.register()
    st = c.api("ai_status")["data"]
    assert st["configured"] and "sk-ant" not in json.dumps(st)


def test_password_change_and_logout(web):
    a, other = Client(web), Client(web)
    a.register()
    other.json("POST", "/auth/login", {"email": "nika@example.ge", "password": "password123"})
    assert other.api("app_info")["ok"]
    assert not a.json("POST", "/auth/password", {"old": "wrong-one", "new": "newpassword1"})[1]["ok"]
    assert a.json("POST", "/auth/password", {"old": "password123", "new": "newpassword1"})[1]["ok"]
    assert a.api("app_info")["ok"]                                # this device stays signed in
    assert other.json("POST", "/api/app_info", {"args": []})[0] == 401
    assert a.json("POST", "/auth/logout")[1]["ok"] and a.cookie is None
    c = Client(web)
    assert not c.json("POST", "/auth/login", {"email": "nika@example.ge", "password": "password123"})[1]["ok"]
    assert c.json("POST", "/auth/login", {"email": "nika@example.ge", "password": "newpassword1"})[1]["ok"]


def test_registration_can_be_closed(bundle, tmp_path):
    srv = WebServer(WebConfig(data_dir=tmp_path / "closed", registration_open=False), bundle=bundle)
    assert Client(srv).register()[1]["error"]["code"] == "auth"
    srv.close()


def test_command_line(web, capsys):
    from mathos.web.__main__ import main
    Client(web).register()
    d = str(web.config.data_dir)
    assert main(["users", "--data", d]) == 0 and "nika@example.ge" in capsys.readouterr().out
    assert main(["admin", "nika@example.ge", "--data", d]) == 0
    assert web.accounts.user_by_email("nika@example.ge")["is_admin"] == 1
    assert main(["admin", "nobody@example.ge", "--data", d]) == 1


def test_many_users_are_closed_when_idle(bundle, tmp_path):
    srv = WebServer(WebConfig(data_dir=tmp_path / "lru", max_open_users=2), bundle=bundle)
    for i in range(4):
        c = Client(srv)
        c.register(f"u{i}@example.ge")
        assert c.api("create_profile", f"მომხმარებელი {i}", 10)["ok"]
    assert srv.users.open_count() <= 2
    c = Client(srv)
    c.json("POST", "/auth/login", {"email": "u0@example.ge", "password": "password123"})
    assert c.api("get_profile")["data"]["name"] == "მომხმარებელი 0"        # reopened from its folder
    srv.close()


# ------------------------------------------------------------------ in a real browser
def test_sign_up_and_use_the_site_in_a_browser(web):
    pw_mod = pytest.importorskip("playwright.sync_api")
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

    class Th(ThreadingMixIn, WSGIServer):
        daemon_threads = True

    class Quiet(WSGIRequestHandler):
        def log_message(self, *a):
            pass
    httpd = make_server("127.0.0.1", 0, web, server_class=Th, handler_class=Quiet)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    errors = []
    try:
        with pw_mod.sync_playwright() as p:
            try:
                browser = p.chromium.launch()
            except Exception as e:  # pragma: no cover
                pytest.skip(f"no browser: {e}")
            page = browser.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: m.type == "error" and errors.append(m.text))
            page.goto(base + "/")
            page.wait_for_selector("#auth-form")
            assert page.locator("#repeat-field").is_hidden()
            page.click("[data-mode=register]")
            assert page.locator("#repeat-field").is_visible()
            page.fill("#email", "student@example.ge")
            page.fill("#password", "password123")
            page.fill("#password2", "password123")
            page.click("#auth-submit")
            page.wait_for_selector("#name")                              # the welcome form of the app
            assert "ანგარიშზე ინახება" in page.inner_text(".welcome")
            page.fill("#name", "ნიკა")
            page.click("button:has-text('დაწყება')")
            page.wait_for_selector(".subject-grid")
            page.click("button.subject-card[data-subject=physics]")
            page.wait_for_selector(".sidebar-foot a")
            assert "student@example.ge" in page.inner_text(".sidebar-foot")
            page.evaluate("location.hash = '#/settings'")
            page.wait_for_selector("#account")
            assert "FREE" in page.inner_text("#account")
            with page.expect_download() as dl:
                page.click("button:has-text('პროგრესის ექსპორტი')")
            assert dl.value.suggested_filename.endswith(".json")
            page.click("#logout")
            page.wait_for_selector("#auth-form")
            page.goto(base + "/#/ph")
            page.wait_for_selector("#auth-form")                          # signed out: back to the sign-in page
            page.fill("#email", "student@example.ge")
            page.fill("#password", "wrong-password")
            page.click("#auth-submit")
            page.wait_for_selector("#auth-error:not([hidden])")
            page.fill("#password", "password123")
            page.click("#auth-submit")
            page.wait_for_selector(".sidebar, .subject-grid")
            browser.close()
    finally:
        httpd.shutdown()
    # the deliberately wrong password is answered with 400, which Chromium reports in the console — nothing else may appear
    assert [e for e in errors if "status of 400" not in e] == [] and sum("status of 400" in e for e in errors) == 1
