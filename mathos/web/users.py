"""One ``Application`` (and ``WebApi``) per signed-in user, over content loaded once.

Every user's learning data is a separate folder ``users/<id>/`` with its own ``mathos.db``, ``settings.json``,
``backups/`` and ``texts/`` — the same layout as the desktop app's ``%APPDATA%\\MathOS``, so all services work
unchanged and a user's folder can be copied into the desktop app (or back). Requests of one user are serialized by a
per-user lock; idle users are closed when more than ``max_open`` are open.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.app import Application, ContentBundle
from mathos.core.clock import Clock
from mathos.core.paths import AppPaths
from mathos.services.ai_review import DEFAULT_MODEL, MODELS, AiKeyStore

log = logging.getLogger(__name__)


class ServerAiKeyStore(AiKeyStore):
    """The site's own key: ``MATHOS_AI_KEY`` (environment) or ``<data>/ai.json`` (``python -m mathos.web ai-key``).
    Users never see or change it."""

    def load(self) -> dict[str, str]:
        stored = super().load()
        env = os.environ.get("MATHOS_AI_KEY", "").strip()
        if not env:
            return stored
        model = os.environ.get("MATHOS_AI_MODEL") or stored.get("model") or DEFAULT_MODEL
        return {"key": env, "model": model if model in MODELS else DEFAULT_MODEL}


@dataclass
class UserEntry:
    user_id: int
    app: Application
    lock: threading.RLock = field(default_factory=threading.RLock)
    last_used: float = field(default_factory=time.monotonic)


class UserApps:
    def __init__(self, data_root: Path, resources: Path, bundle: ContentBundle, *, clock: Clock | None = None,
                 ai_store: AiKeyStore | None = None, max_open: int = 200) -> None:
        self.data_root, self.resources, self.bundle = data_root, resources, bundle
        self.clock = clock
        self.ai_store = ai_store or ServerAiKeyStore(data_root / "ai.json")
        self.max_open = max_open
        self._entries: OrderedDict[int, UserEntry] = OrderedDict()
        self._lock = threading.Lock()

    def folder(self, user_id: int) -> Path:
        return self.data_root / "users" / str(int(user_id))

    def get(self, user_id: int) -> UserEntry:
        uid = int(user_id)
        with self._lock:
            entry = self._entries.get(uid)
            if entry is not None:
                self._entries.move_to_end(uid)
                entry.last_used = time.monotonic()
                return entry
        paths = AppPaths(resources=self.resources, user_data=self.folder(uid))
        app = Application.build(paths, self.clock, bundle=self.bundle, ai_store=self.ai_store)
        with self._lock:
            existing = self._entries.get(uid)
            if existing is not None:              # another request built it meanwhile
                app.close()
                return existing
            entry = UserEntry(uid, app)
            self._entries[uid] = entry
            self._evict()
            return entry

    def _evict(self) -> None:
        for uid in list(self._entries):
            if len(self._entries) <= self.max_open:
                return
            entry = self._entries[uid]
            if entry.lock.acquire(blocking=False):
                try:
                    entry.app.close()
                finally:
                    entry.lock.release()
                del self._entries[uid]
                log.debug("closed idle user %s", uid)

    def drop(self, user_id: int) -> None:
        with self._lock:
            entry = self._entries.pop(int(user_id), None)
        if entry is not None:
            with entry.lock:
                entry.app.close()

    def open_count(self) -> int:
        return len(self._entries)

    def close_all(self) -> None:
        with self._lock:
            entries = list(self._entries.values())
            self._entries.clear()
        for e in entries:
            with e.lock:
                e.app.close()

    def stats(self) -> dict[str, Any]:
        return {"open": self.open_count(), "max_open": self.max_open}
