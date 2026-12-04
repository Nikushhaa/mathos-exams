"""Filesystem locations.

Two kinds of locations exist:

* **Resources** (read-only): ``content/`` and ``ui/``. In development they sit
  next to the package; in a PyInstaller build they are unpacked under
  ``sys._MEIPASS``.
* **User data** (read-write): database, settings, logs, backups. These live in
  the user's profile directory and are NEVER inside the install folder, so
  reinstalling or upgrading the app cannot destroy progress.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "MathOS"
ENV_HOME = "MATHOS_HOME"


def resource_root() -> Path:
    """Directory that contains ``content/`` and ``ui/``."""
    frozen_root = getattr(sys, "_MEIPASS", None)
    if frozen_root:
        return Path(frozen_root)
    # mathos/core/paths.py -> project root is two levels above the package
    return Path(__file__).resolve().parents[2]


def default_user_data_dir() -> Path:
    override = os.environ.get(ENV_HOME)
    if override:
        return Path(override).expanduser().resolve()
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    xdg = os.environ.get("XDG_DATA_HOME")
    return Path(xdg) / APP_NAME if xdg else Path.home() / ".local" / "share" / APP_NAME


@dataclass(frozen=True)
class AppPaths:
    resources: Path
    user_data: Path

    @property
    def content_dir(self) -> Path:
        return self.resources / "content"

    @property
    def ui_dir(self) -> Path:
        return self.resources / "ui"

    @property
    def database_file(self) -> Path:
        return self.user_data / "mathos.db"

    @property
    def settings_file(self) -> Path:
        return self.user_data / "settings.json"

    @property
    def logs_dir(self) -> Path:
        return self.user_data / "logs"

    @property
    def backups_dir(self) -> Path:
        return self.user_data / "backups"

    @property
    def texts_dir(self) -> Path:
        """The student's own texts of literary works (Phase 14): texts/<subject>/<work-id>.md"""
        return self.user_data / "texts"

    def ensure_user_dirs(self) -> None:
        for directory in (self.user_data, self.logs_dir, self.backups_dir):
            directory.mkdir(parents=True, exist_ok=True)

    @classmethod
    def detect(cls) -> "AppPaths":
        return cls(resources=resource_root(), user_data=default_user_data_dir())
