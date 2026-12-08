"""The ``Api`` as the website serves it: the same endpoints, with the desktop-only parts replaced.

* ``export_progress`` returns the JSON as text (the browser downloads it) instead of writing a file on the server.
* ``app_info`` hides the server's folders and adds the account (``web``).
* The AI key belongs to the site: ``ai_save_key`` / ``ai_clear_key`` are refused, ``ai_status`` hides the key.
* ``list_backups`` — the server keeps its own backups; users do not see server files.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mathos.api import Api, _endpoint
from mathos.app import Application
from mathos.core.errors import MathOSError
from mathos.services.backup import BackupService

log = logging.getLogger("mathos.web")


class WebOnlyError(MathOSError):
    code = "not_on_web"


class WebApi(Api):
    def __init__(self, app: Application, account: dict[str, Any]) -> None:
        super().__init__(app, None)
        self.account = account

    @_endpoint
    def app_info(self) -> dict[str, Any]:
        info = Api.app_info.__wrapped__(self)  # type: ignore[attr-defined]
        info.pop("data_dir", None)
        info["native_dialogs"] = False
        info["web"] = {"email": self.account["email"], "plan": self.account["plan"], "plan_until": self.account["plan_until"]}
        return info

    @_endpoint
    def export_progress(self) -> dict[str, Any]:
        self._app.profile.require()
        name = BackupService.default_export_name(self._app.clock.now())
        text = json.dumps(self._app.backups.export_data(), ensure_ascii=False, indent=1)
        self._app.profile.log("export")
        return {"filename": name, "text": text}

    @_endpoint
    def list_backups(self) -> list[dict[str, Any]]:
        return []

    @_endpoint
    def ai_status(self) -> dict[str, Any]:
        st = self._app.ka_essay.reviewer.store.status()
        return {"configured": st["configured"], "model": st["model"], "models": st["models"], "masked": "", "web": True}

    @_endpoint
    def ai_save_key(self, key: str = "", model: str | None = None) -> dict[str, Any]:
        raise WebOnlyError("ai key", message_ka="საიტზე AI-შეფასების გასაღებს საიტი თავად იყენებს — მისი შეცვლა აქ არ შეიძლება.")

    @_endpoint
    def ai_clear_key(self) -> dict[str, Any]:
        raise WebOnlyError("ai key", message_ka="საიტზე AI-შეფასების გასაღებს საიტი თავად იყენებს — მისი შეცვლა აქ არ შეიძლება.")

    @_endpoint
    def log_client_error(self, message: str, source: str = "") -> bool:
        log.warning("UI error, user %s (%s): %s", self.account["id"], str(source)[:200], str(message)[:1000])
        return True
