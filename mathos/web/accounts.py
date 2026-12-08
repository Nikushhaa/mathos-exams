"""Accounts for the web version: users, sessions and login rate limits — ``accounts.db`` (SQLite) in the data folder.

* Passwords: ``hashlib.scrypt`` (n=2¹⁴, r=8, p=1, 16-byte salt), stored as ``scrypt$n$r$p$salt$hash`` (base64).
* Sessions: a random 32-byte token in an HttpOnly cookie; only its SHA-256 is stored, so a copy of the database does
  not let anyone log in. Sessions last ``SESSION_DAYS`` and are extended when used.
* Plans (stage W2): ``plan`` is ``free`` or ``paid``; ``plan_until`` (ISO date) ends a paid period, NULL = no end.

The learning data of every user lives in a separate folder (``users/<id>/``), exactly like the desktop app's.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import sqlite3
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError

SESSION_DAYS = 30
MIN_PASSWORD, MAX_PASSWORD = 8, 200
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id             INTEGER PRIMARY KEY,
  email          TEXT NOT NULL UNIQUE,
  pw_hash        TEXT NOT NULL,
  created_at     TEXT NOT NULL,
  last_login_at  TEXT,
  is_admin       INTEGER NOT NULL DEFAULT 0,
  disabled       INTEGER NOT NULL DEFAULT 0,
  plan           TEXT NOT NULL DEFAULT 'free',
  plan_until     TEXT
);
CREATE TABLE IF NOT EXISTS sessions (
  token_hash     TEXT PRIMARY KEY,
  user_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at     TEXT NOT NULL,
  expires_at     TEXT NOT NULL,
  last_seen_at   TEXT NOT NULL,
  user_agent     TEXT
);
CREATE INDEX IF NOT EXISTS ix_sessions_user ON sessions(user_id);
"""


class AuthError(MathOSError):
    code = "auth"


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    b64 = lambda b: base64.b64encode(b).decode("ascii")  # noqa: E731
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${b64(salt)}${b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        kind, n, r, p, salt, digest = stored.split("$")
        if kind != "scrypt":
            return False
        got = hashlib.scrypt(password.encode("utf-8"), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p),
                             dklen=len(base64.b64decode(digest)))
        return hmac.compare_digest(got, base64.b64decode(digest))
    except (ValueError, TypeError):
        return False


_DUMMY_HASH = hash_password(secrets.token_hex(8))      # so a wrong email costs as much time as a wrong password


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("ascii", "ignore")).hexdigest()


def normalize_email(email: Any) -> str:
    return str(email or "").strip().lower()


def check_password_rules(password: Any) -> str:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise AuthError("weak password", message_ka=f"პაროლი მინიმუმ {MIN_PASSWORD} სიმბოლო უნდა იყოს.")
    if len(password) > MAX_PASSWORD:
        raise AuthError("long password", message_ka="პაროლი ძალიან გრძელია.")
    return password


class RateLimiter:
    """At most ``limit`` events per key in ``window`` seconds (in memory — enough for one server process)."""

    def __init__(self, limit: int, window: float) -> None:
        self.limit, self.window = limit, window
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _trim(self, q: deque[float], now: float) -> None:
        while q and now - q[0] > self.window:
            q.popleft()

    def blocked(self, key: str) -> bool:
        with self._lock:
            q = self._events[key]
            self._trim(q, time.monotonic())
            return len(q) >= self.limit

    def hit(self, key: str) -> None:
        with self._lock:
            q = self._events[key]
            now = time.monotonic()
            self._trim(q, now)
            q.append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)


class AccountStore:
    def __init__(self, path: Path, clock: Clock | None = None) -> None:
        self.path, self.clock = path, clock or Clock()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.execute("PRAGMA journal_mode = WAL")
        self._conn.executescript(SCHEMA)
        self.login_by_ip = RateLimiter(30, 15 * 60)
        self.login_by_email = RateLimiter(8, 15 * 60)
        self.register_by_ip = RateLimiter(10, 60 * 60)

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _q(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, args).fetchall()

    def _x(self, sql: str, args: tuple = ()) -> sqlite3.Cursor:
        with self._lock:
            return self._conn.execute(sql, args)

    def _now(self) -> datetime:
        return self.clock.now().replace(tzinfo=None, microsecond=0)

    @staticmethod
    def public(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        return {"id": row["id"], "email": row["email"], "created_at": row["created_at"], "is_admin": bool(row["is_admin"]),
                "plan": row["plan"], "plan_until": row["plan_until"]}

    # ------------------------------------------------------------ users
    def user(self, user_id: int) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM users WHERE id = ?", (int(user_id),))
        return dict(rows[0]) if rows else None

    def user_by_email(self, email: str) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM users WHERE email = ?", (normalize_email(email),))
        return dict(rows[0]) if rows else None

    def users(self) -> list[dict[str, Any]]:
        return [dict(r) for r in self._q("SELECT * FROM users ORDER BY id")]

    def register(self, email: Any, password: Any, ip: str = "") -> dict[str, Any]:
        if ip and self.register_by_ip.blocked(ip):
            raise AuthError("rate", message_ka="ძალიან ბევრი რეგისტრაცია ამ მისამართიდან. სცადე მოგვიანებით.")
        mail = normalize_email(email)
        if len(mail) > 254 or not EMAIL_RE.match(mail):
            raise AuthError("bad email", message_ka="ელფოსტის მისამართი არასწორია.")
        check_password_rules(password)
        if self.user_by_email(mail):
            raise AuthError("exists", message_ka="ამ ელფოსტით ანგარიში უკვე არსებობს — შედი.")
        try:
            cur = self._x("INSERT INTO users (email, pw_hash, created_at) VALUES (?,?,?)",
                          (mail, hash_password(password), self._now().isoformat()))
        except sqlite3.IntegrityError:
            raise AuthError("exists", message_ka="ამ ელფოსტით ანგარიში უკვე არსებობს — შედი.") from None
        if ip:
            self.register_by_ip.hit(ip)
        return self.user(int(cur.lastrowid))  # type: ignore[return-value]

    def authenticate(self, email: Any, password: Any, ip: str = "") -> dict[str, Any]:
        mail = normalize_email(email)
        if (ip and self.login_by_ip.blocked(ip)) or self.login_by_email.blocked(mail):
            raise AuthError("rate", message_ka="ძალიან ბევრი წარუმატებელი ცდა. სცადე 15 წუთში.")
        user = self.user_by_email(mail)
        ok = verify_password(str(password or ""), user["pw_hash"] if user else _DUMMY_HASH)
        if not user or not ok:
            if ip:
                self.login_by_ip.hit(ip)
            self.login_by_email.hit(mail)
            raise AuthError("bad login", message_ka="ელფოსტა ან პაროლი არასწორია.")
        if user["disabled"]:
            raise AuthError("disabled", message_ka="ანგარიში დაბლოკილია.")
        self.login_by_email.reset(mail)
        self._x("UPDATE users SET last_login_at = ? WHERE id = ?", (self._now().isoformat(), user["id"]))
        return user

    def change_password(self, user_id: int, old: Any, new: Any) -> None:
        user = self.user(user_id)
        if not user or not verify_password(str(old or ""), user["pw_hash"]):
            raise AuthError("bad password", message_ka="ამჟამინდელი პაროლი არასწორია.")
        check_password_rules(new)
        self._x("UPDATE users SET pw_hash = ? WHERE id = ?", (hash_password(new), user_id))

    def set_plan(self, user_id: int, plan: str, until: str | None = None) -> dict[str, Any]:
        if plan not in ("free", "paid"):
            raise ValueError(plan)
        self._x("UPDATE users SET plan = ?, plan_until = ? WHERE id = ?", (plan, until if plan == "paid" else None, int(user_id)))
        return self.user(user_id)  # type: ignore[return-value]

    def set_admin(self, user_id: int, admin: bool = True) -> None:
        """Only from the server's command line (``python -m mathos.web admin <email>``) — never from the site."""
        self._x("UPDATE users SET is_admin = ? WHERE id = ?", (1 if admin else 0, int(user_id)))

    def set_disabled(self, user_id: int, disabled: bool) -> None:
        self._x("UPDATE users SET disabled = ? WHERE id = ?", (1 if disabled else 0, int(user_id)))
        if disabled:
            self._x("DELETE FROM sessions WHERE user_id = ?", (int(user_id),))

    # ------------------------------------------------------------ sessions
    def create_session(self, user_id: int, user_agent: str = "") -> str:
        token = secrets.token_urlsafe(32)
        now = self._now()
        self._x("INSERT INTO sessions (token_hash, user_id, created_at, expires_at, last_seen_at, user_agent) VALUES (?,?,?,?,?,?)",
                (_token_hash(token), int(user_id), now.isoformat(), (now + timedelta(days=SESSION_DAYS)).isoformat(), now.isoformat(),
                 (user_agent or "")[:200]))
        return token

    def user_for_token(self, token: str | None) -> dict[str, Any] | None:
        if not token or len(token) > 100:
            return None
        th = _token_hash(token)
        rows = self._q("SELECT s.expires_at, s.last_seen_at, u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?", (th,))
        if not rows:
            return None
        row = rows[0]
        now = self._now()
        if datetime.fromisoformat(row["expires_at"]) <= now or row["disabled"]:
            self._x("DELETE FROM sessions WHERE token_hash = ?", (th,))
            return None
        if now - datetime.fromisoformat(row["last_seen_at"]) > timedelta(hours=1):          # sliding expiry
            self._x("UPDATE sessions SET last_seen_at = ?, expires_at = ? WHERE token_hash = ?",
                    (now.isoformat(), (now + timedelta(days=SESSION_DAYS)).isoformat(), th))
        return {k: row[k] for k in row.keys() if k not in ("expires_at", "last_seen_at")}

    def delete_session(self, token: str | None) -> None:
        if token:
            self._x("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))

    def delete_sessions(self, user_id: int, keep: str | None = None) -> None:
        self._x("DELETE FROM sessions WHERE user_id = ? AND token_hash != ?", (int(user_id), _token_hash(keep) if keep else ""))

    def purge_expired(self) -> int:
        return self._x("DELETE FROM sessions WHERE expires_at <= ?", (self._now().isoformat(),)).rowcount
