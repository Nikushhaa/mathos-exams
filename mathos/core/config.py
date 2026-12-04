"""Application settings stored as JSON in the user-data directory.

Settings are deliberately small and typed. The daily goal belongs to the profile
(database), not here. Unknown keys from a newer version are preserved on save so downgrading never silently drops them.
A corrupted settings file is moved aside (``settings.json.corrupt``) and
defaults are used — the app must always start.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

THEMES = ("dark", "midnight")
LANGUAGES = ("ka",)
SUBJECT_IDS = ("math", "georgian", "history", "geography", "physics", "english")      # subjects that can be opened (see content/subjects.json)


@dataclass
class Settings:
    language: str = "ka"
    theme: str = "dark"
    preferred_difficulty: int = 2
    sound: bool = False
    animations: bool = True
    subject: str = "math"                 # the subject opened last (Phase 13)
    ask_subject_on_start: bool = True     # show the subject chooser every time the app opens
    extra: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> "Settings":
        if self.language not in LANGUAGES:
            self.language = "ka"
        if self.theme not in THEMES:
            self.theme = "dark"
        self.preferred_difficulty = _clamp_int(self.preferred_difficulty, 1, 6, 2)
        self.sound = bool(self.sound)
        self.animations = bool(self.animations)
        self.subject = self.subject if isinstance(self.subject, str) and self.subject in SUBJECT_IDS else "math"
        self.ask_subject_on_start = bool(self.ask_subject_on_start)
        return self

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        extra = data.pop("extra")
        return {**extra, **data}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Settings":
        known = {f.name for f in fields(cls)} - {"extra"}
        kwargs = {k: v for k, v in data.items() if k in known}
        extra = {k: v for k, v in data.items() if k not in known}
        return cls(**kwargs, extra=extra).validate()


def _clamp_int(value: Any, lo: int, hi: int, default: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, number))


class SettingsStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> Settings:
        if not self.path.exists():
            return Settings()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("settings root must be an object")
            return Settings.from_dict(data)
        except (OSError, ValueError) as exc:
            log.error("Settings file unreadable (%s); using defaults", exc)
            try:
                self.path.replace(self.path.with_suffix(".json.corrupt"))
            except OSError:
                pass
            return Settings()

    def save(self, settings: Settings) -> None:
        """Atomic write: write temp file then replace, so a crash never leaves half a file."""
        settings.validate()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(settings.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)
